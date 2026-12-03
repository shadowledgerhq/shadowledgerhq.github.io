"""SPEC_OPTIM v2 : améliorer la meilleure run (BOT). Usage :
    python3 pipeline/optim/optim.py [bot] [--tirages N] [--faisceau N] [--sortie DOSSIER] [--rapide]
Écrit `videos/<semaine_video>/<mode>/optim/resultats.json` et `_rapport.md`. Stdlib seulement ; graine fixe (résultats reproductibles).
"""
import argparse
import json
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opt_calibrage as calibrage  # noqa: E402
import opt_donnees as donnees  # noqa: E402
import opt_recherche as recherche  # noqa: E402
from opt_moteur import simuler  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _seq_json(seq):
    return [{"action": (f"relais→{x[0][1]}" if isinstance(x[0], tuple) else x[0]), "attente": x[1]} for x in seq]


def _seq_de_json(l):
    return [((("relais", d["action"][len("relais→"):]) if d["action"].startswith("relais→") else d["action"]), d["attente"]) for d in l]


def tirer_hyp(cfg_mode, rng):
    """Un jeu d'hypothèses tiré dans leurs plages (SPEC §5)."""
    h = {}
    for k, v in cfg_mode["hypotheses"].items():
        if "plage" in v:
            h[k] = rng.uniform(*v["plage"])
        elif "options" in v:
            h[k] = rng.choice(v["options"])
    return h


def tirer_stats(equipe_tous, rng, plage):
    return {c: rng.uniform(*plage) for c in equipe_tous}


def preparer(root, cfg_mode, infos, hyp=None, mc=None):
    """Monde de la base calibré : (monde, séquence mesurée, pv, écarts, notes)."""
    eq = cfg_mode["equipe_base"]["chasseurs"]
    monde, opt, rl = donnees.construire(root, cfg_mode, eq, hyp=hyp, infos=infos, mc=mc)
    seq, notes = donnees.sequence_base(root, cfg_mode, cfg_mode["base"]["video_id"], eq)
    if seq is None:
        raise SystemExit("rejeu de la base impossible : " + "; ".join(notes))
    pv, ecarts, _ = calibrage.calibrer(monde, seq, "sjw", cfg_mode["base"]["phases"], iterations=40)
    return monde, seq, pv, ecarts, notes


def evaluer(root, cfg_mode, infos, variante, pv, hyp=None, mc=None):
    monde, _, _ = donnees.construire(root, cfg_mode, variante["equipe"], variante.get("choix"), hyp=hyp, infos=infos, mc=mc)
    monde.pv = list(pv)
    return simuler(monde, variante["seq"], "sjw").fin


def chercher(root, cfg_mode, infos, pv, rech, rng, journal):
    """Équipes → faisceau → recuit → timings. Retourne les variantes (équipe, séquence) classées par chrono simulé."""
    base_eq = cfg_mode["equipe_base"]["chasseurs"]
    liste = recherche.equipes(cfg_mode, infos, rech["equipes_max"])
    if sorted(base_eq) not in [sorted(e) for e in liste]:
        liste.append(list(base_eq))
    journal.append(f"{len(liste)} équipe(s) candidates (1 Briseur requis, tri statique)")
    rapides = []
    for eq in liste:
        m, _, _ = donnees.construire(root, cfg_mode, eq, infos=infos)
        m.pv = list(pv)
        rapides.append((recherche.fin(m, []), eq))
    rapides.sort(key=lambda x: (x[0], x[1]))
    detail = [eq for _, eq in rapides[:rech["equipes_detaillees"]]]
    if base_eq not in detail:
        detail.append(list(base_eq))
    imposees = [list(e["chasseurs"]) for e in cfg_mode.get("equipes_imposees", [])]
    est_imposee = lambda eq: sorted(eq) in [sorted(i) for i in imposees]
    for eq in imposees:                                   # équipes demandées par Theorycraft : toujours détaillées (faisceau complet)
        if sorted(eq) not in [sorted(d) for d in detail]:
            detail.append(eq)
    variantes = []
    for eq in detail:
        m, _, _ = donnees.construire(root, cfg_mode, eq, infos=infos)
        m.pv = list(pv)
        larg = rech["faisceau"] if eq == base_eq or eq == detail[0] or est_imposee(eq) else rech["faisceau_equipes"]
        res = recherche.faisceau(m, "sjw", larg, rech["profondeur"])[: rech["recuit_top"]]
        res.append((recherche.fin(m, []), []))
        meilleurs = []
        for f, s in res:
            f2, s2 = recherche.recuit(m, "sjw", s, rech["recuit_iterations"], rng)
            meilleurs.append((f2, s2))
        meilleurs.sort(key=lambda x: x[0])
        f3, s3 = recherche.timings(m, "sjw", meilleurs[0][1], rech["timings_pas"], rech["timings_max"])
        variantes.append({"equipe": list(eq), "choix": {}, "seq": s3, "fin": f3, "genre": "equipe+rotation", "imposee": est_imposee(eq)})
    variantes.sort(key=lambda v: v["fin"])
    return variantes


def leviers_isoles(root, cfg_mode, infos, pv, seq_base_opt):
    """Effet isolé de chaque option de levier variable : même équipe de base, même séquence optimisée, seule l'option change."""
    base_eq = cfg_mode["equipe_base"]["chasseurs"]
    out = []
    for l in cfg_mode["leviers"]:
        if l["statut"] != "variable":
            continue
        options = l["options"] if isinstance(l["options"], list) else donnees.options_ombres(root)
        for o in options:
            if o["id"] == l["base"]:
                continue
            out.append({"equipe": list(base_eq), "choix": {l["id"]: o["id"]}, "seq": seq_base_opt, "genre": "levier",
                        "levier": l["id"], "option": o["id"], "etiquette": o.get("etiquette", "source")})
    return out


def monte_carlo(root, cfg_mode, infos, variantes, tirages, rng, total_reel):
    """Δ de chaque variante sur `tirages` jeux d'hypothèses, recalibrés à chaque fois (SPEC §5)."""
    tous = sorted({c for v in variantes for c in v["equipe"]} | set(cfg_mode["equipe_base"]["chasseurs"]))
    plage = cfg_mode["hypotheses"]["stats"]["plage"]
    deltas = [[] for _ in variantes]
    base_tot = []
    for _ in range(tirages):
        hyp = tirer_hyp(cfg_mode, rng)
        hyp.pop("stats", None)
        mc = tirer_stats(tous, rng, plage)
        monde, seq, pv, _, _ = preparer(root, cfg_mode, infos, hyp, mc)
        base_tot.append(sum(cfg_mode["base"]["phases"]))
        ref = {}
        for i, v in enumerate(variantes):
            f = evaluer(root, cfg_mode, infos, v, pv, hyp, mc)
            if v.get("reference") is not None:
                cle = v["reference"]
                if cle not in ref:
                    ref[cle] = evaluer(root, cfg_mode, infos, variantes[cle], pv, hyp, mc)
                deltas[i].append(f - ref[cle])
            else:
                deltas[i].append(f - total_reel)
    return deltas


def _quantile(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    i = int(k)
    return xs[i] + (xs[min(i + 1, len(xs) - 1)] - xs[i]) * (k - i)


def lancer(root=RACINE, mode="bot", tirages=None, faisceau=None, sortie=None, rapide=False):
    cfg = donnees.config(root)
    cfg_mode = cfg[mode]
    rech = dict(cfg_mode["recherche"])
    if faisceau:
        rech["faisceau"] = faisceau
    if rapide:
        rech.update(equipes_max=20, equipes_detaillees=2, faisceau=40, faisceau_equipes=15, recuit_top=3, recuit_iterations=60, tirages=10)
    tirages = rech["tirages"] if tirages is None else tirages
    rng = random.Random(rech["graine"])
    infos = donnees.infos_chasseurs(root, cfg_mode)
    journal = []
    total_reel = round(sum(cfg_mode["base"]["phases"]), 3)
    monde, seq, pv, ecarts, notes = preparer(root, cfg_mode, infos)
    base_ok = all(e is not None and abs(e) <= 0.05 for e in ecarts)
    # validation croisée (mêmes PV)
    validation = []
    for v in cfg_mode["validation"]:
        s2, n2 = donnees.sequence_base(root, cfg_mode, v["video_id"], cfg_mode["equipe_base"]["chasseurs"])
        if s2 is None:
            validation.append({"joueur": v["joueur"], "video_id": v["video_id"], "erreur_s": None, "note": "; ".join(n2)})
            continue
        e = simuler(monde, s2, "sjw", au_plus_tot=True, completer=True)
        validation.append({"joueur": v["joueur"], "video_id": v["video_id"], "chrono_reel": round(sum(v["phases"]), 3),
                           "chrono_simule": round(e.fin, 3), "erreur_s": round(e.fin - sum(v["phases"]), 3), "note": "; ".join(n2)})
    erreurs = [abs(v["erreur_s"]) for v in validation if v["erreur_s"] is not None]
    a_verifier = (not base_ok) or (not erreurs) or max(erreurs) > 0.15
    # références : base rejouée au plus tôt, base (même équipe) cherchée comme les variantes
    seq_tot = [(x[0], 0.0) for x in seq]
    variantes = [{"equipe": list(cfg_mode["equipe_base"]["chasseurs"]), "choix": {}, "seq": seq_tot, "genre": "base_au_plus_tot",
                  "fin": simuler(monde, seq_tot, "sjw").fin}]
    trouvees = chercher(root, cfg_mode, infos, pv, rech, rng, journal)
    variantes += trouvees
    i_base_opt = next(i for i, v in enumerate(variantes) if v["genre"] == "equipe+rotation" and v["equipe"] == cfg_mode["equipe_base"]["chasseurs"])
    for v in variantes:
        if v["genre"] == "equipe+rotation" and v is not variantes[i_base_opt]:
            v["reference_relative"] = i_base_opt
    lev = leviers_isoles(root, cfg_mode, infos, pv, variantes[i_base_opt]["seq"])
    for v in lev:
        v["fin"] = evaluer(root, cfg_mode, infos, v, pv)
        v["reference"] = i_base_opt
    # Monte Carlo : Δ contre la run réelle (variantes) et Δ relatif (leviers, équipes) contre l'équipe de base optimisée
    gardees = variantes[: 1 + rech["variantes_mc"]] + [v for v in variantes[1 + rech["variantes_mc"]:] if v.get("imposee")]
    a_tester = gardees + lev
    rel = []
    for v in gardees[1:]:
        if "reference_relative" in v:
            rel.append(dict(v, reference=v["reference_relative"], genre="equipe_relatif"))
    a_tester += rel
    deltas = monte_carlo(root, cfg_mode, infos, a_tester, tirages, random.Random(rech["graine"] + 1), total_reel) if tirages else [[] for _ in a_tester]
    sortie_v = []
    for v, d in zip(a_tester, deltas):
        ref_fin = variantes[v["reference"]]["fin"] if v.get("reference") is not None else total_reel
        r = {"genre": v["genre"], "imposee": bool(v.get("imposee")), "equipe": v["equipe"], "choix": v.get("choix", {}), "levier": v.get("levier"), "option": v.get("option"),
             "sequence": _seq_json(v["seq"]), "chrono_simule": round(v["fin"], 3),
             "delta_s": round(v["fin"] - ref_fin, 3),
             "reference": "équipe de base optimisée" if v.get("reference") is not None else f"run réelle ({total_reel} s)",
             "delta_median": round(statistics.median(d), 3) if d else None,
             "intervalle_5_95": [round(_quantile(d, 0.05), 3), round(_quantile(d, 0.95), 3)] if d else None,
             "part_meilleure": round(sum(1 for x in d if x < 0) / len(d), 3) if d else None,
             "robuste_mc": bool(d) and sum(1 for x in d if x < 0) / len(d) >= 0.95,
             "robuste": bool(d) and sum(1 for x in d if x < 0) / len(d) >= 0.95 and not a_verifier,
             "a_verifier": a_verifier or v.get("etiquette") == "hypothese",
             "chasseurs_sortis_apres": [c for c in v["equipe"] if infos[c]["apres_semaine"]]}
        sortie_v.append(r)
    res = {"spec": cfg.get("spec"), "mode": mode, "semaine_donnees": cfg_mode["semaine_donnees"], "base": {
        "joueur": cfg_mode["base"]["joueur"], "video_id": cfg_mode["base"]["video_id"], "phases": cfg_mode["base"]["phases"],
        "chrono": total_reel, "pv_calibres": [round(x, 3) for x in pv], "ecarts_phase_s": ecarts, "acceptee": base_ok, "notes": notes},
        "fidelite": {"base_au_plus_tot_s": round(variantes[0]["fin"], 3), "ratio": round(variantes[0]["fin"] / total_reel, 3),
                     "seuil": 0.8, "fidele": variantes[0]["fin"] >= 0.8 * total_reel},
        "animations_mesurees": {k: round(v, 2) for k, v in donnees.animations_mesurees(root, cfg_mode).items()},
        "validation": validation, "resultats_a_verifier": a_verifier, "tirages": tirages, "graine": rech["graine"],
        "recherche": rech, "journal": journal, "hypotheses": cfg_mode["hypotheses"],
        "leviers": [{k: l[k] for k in ("id", "categorie", "statut", "source") if k in l} for l in cfg_mode["leviers"]],
        "variantes": sortie_v}
    sortie = sortie or os.path.join(root, "videos", cfg_mode["semaine_video"], mode, "optim")
    os.makedirs(sortie, exist_ok=True)
    with open(os.path.join(sortie, "resultats.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    with open(os.path.join(sortie, "_rapport.md"), "w", encoding="utf-8") as f:
        f.write(rapport(res))
    return res


def _fmt(x):
    return "—" if x is None else f"{x:+.2f} s"


def rapport(r):
    L = [f"# Optimisation {r['mode'].upper()} — semaine {r['semaine_donnees']} (SPEC_OPTIM v2)", ""]
    fi = r["fidelite"]
    if not fi["fidele"]:
        L += [f"> **MODÈLE NON FIDÈLE** : la base rejouée au plus tôt finit en {fi['base_au_plus_tot_s']} s, soit {fi['ratio']:.0%} du chrono réel "
              f"({r['base']['chrono']} s, seuil 80 %). Aucun Δ absolu (contre la run réelle) ne doit être repris ; seuls les Δ relatifs sont lisibles.", ""]
    b = r["base"]
    L += [f"**Base** : {b['joueur']} ({b['video_id']}), {b['chrono']} s, phases {b['phases']}. Calibration : écarts par phase {b['ecarts_phase_s']} "
          f"→ {'acceptée' if b['acceptee'] else 'REJETÉE (écart > 0,05 s)'}. PV calibrés (unités du modèle) : {b['pv_calibres']}."]
    for n in b["notes"]:
        L.append(f"- {n}")
    am = r.get("animations_mesurees") or {}
    L.append("- Animations : " + ("mesurées par le relevé de rotation [à vérifier], médiane par bouton : " + ", ".join(f"{k} {v} s" for k, v in sorted(am.items()))
                                  if am else "non mesurées, hypothèse `anim_defaut` (1,0 s, ultime × 1,6)"))
    L += ["", "## Validation croisée (mêmes PV)"]
    for v in r["validation"]:
        L.append(f"- {v['joueur']} ({v['video_id']}) : " + (f"réel {v['chrono_reel']} s, simulé {v['chrono_simule']} s, erreur {v['erreur_s']:+.3f} s"
                                                             if v["erreur_s"] is not None else f"non évaluable ({v['note']})"))
    if r["resultats_a_verifier"]:
        L += ["", "**Tous les résultats sont « à vérifier »** : base rejetée, validation non évaluable ou erreur > 0,15 s. "
              "Les Δ contre la run réelle mesurent surtout l'écart entre le modèle et le jeu ; les Δ relatifs (même modèle, même effort de "
              "recherche, seule l'équipe ou une option change) sont plus fiables."]
    L += ["", f"## Variantes (Monte Carlo : {r['tirages']} tirages, graine {r['graine']})", "",
          "| # | Genre | Équipe / levier | Chrono simulé | Δ | Δ médian | 5-95 % | Δ < 0 dans ≥ 95 % des tirages | Référence |", "|---|---|---|---|---|---|---|---|---|"]
    for i, v in enumerate(r["variantes"]):
        nom = f"{v['levier']} = {v['option']}" if v["levier"] else ", ".join(v["equipe"])
        if v.get("imposee"):
            nom += " [équipe demandée]"
        if v["chasseurs_sortis_apres"]:
            nom += f" (sorti après la semaine : {', '.join(v['chasseurs_sortis_apres'])})"
        iv = v["intervalle_5_95"]
        L.append(f"| {i + 1} | {v['genre']} | {nom} | {v['chrono_simule']} | {_fmt(v['delta_s'])} | {_fmt(v['delta_median'])} | "
                 f"{'—' if not iv else f'{iv[0]:+.2f} / {iv[1]:+.2f}'} | {'oui' if v['robuste_mc'] else 'non'} | {v['reference']} |")
    lev = sorted([v for v in r["variantes"] if v["genre"] == "levier"], key=lambda v: (v["delta_median"] if v["delta_median"] is not None else v["delta_s"]))
    L += ["", "## Leviers classés (effet isolé, base de `tc_pistes`)"]
    for v in lev[:15]:
        L.append(f"- {v['levier']} = {v['option']} : {_fmt(v['delta_median'] if v['delta_median'] is not None else v['delta_s'])}"
                 f"{' (Δ < 0 dans ≥ 95 % des tirages)' if v['robuste_mc'] else ''}")
    L += ["", "## Leviers non explorés ou fixes"]
    for l in r["leviers"]:
        if l["statut"] != "variable":
            L.append(f"- {l['id']} ({l['categorie']}) : {l['statut']} — {l['source']}")
    L += ["", "## Limites", "- Exploration guidée, pas exhaustive : équipes triées puis "
          f"{r['recherche']['equipes_detaillees']} détaillées, faisceau {r['recherche']['faisceau']}, recuit sur {r['recherche']['recuit_top']} séquences.",
          "- Décalages de timing seulement positifs : chaque action part déjà au plus tôt.",
          "- PM, esquives, position du boss, sous-boss et cinématiques (chrono en pause) non modélisés ; animations, Bris et surcharge = hypothèses avec plage.",
          "- Relevé d'animation (SPEC §2) pas encore fait : à ajouter au relevé de rotation sur le PC."]
    for j in r["journal"]:
        L.append(f"- {j}")
    return "\n".join(L) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("mode", nargs="?", default="bot")
    p.add_argument("--tirages", type=int)
    p.add_argument("--faisceau", type=int)
    p.add_argument("--sortie")
    p.add_argument("--rapide", action="store_true", help="réglages réduits (essai)")
    a = p.parse_args(argv)
    r = lancer(RACINE, a.mode, a.tirages, a.faisceau, a.sortie, a.rapide)
    print(f"{len(r['variantes'])} variante(s) ; résultats à vérifier : {r['resultats_a_verifier']}")


if __name__ == "__main__":
    main()
