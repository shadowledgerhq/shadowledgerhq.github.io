#!/usr/bin/env python3
"""Tableau de bord chiffré : début (base du 17/12) vs aujourd'hui + tendance.

Usage : python3 pipeline/tableau_bord.py [--tests "897 passés, 2 échecs"] [--base]
 - lit uniquement le dépôt (data/runs, data/processed.json, data/pcs, data/builds) ;
 - journal des passages PC : data/tableau_bord_passages.jsonl (dédoublonné, survit aux clones courts) ;
 - base figée : data/tableau_bord_base.json (créée une fois, --base pour la refaire) ;
 - historique quotidien : data/tableau_bord_historique.jsonl ; sortie : docs/TABLEAU_DE_BORD.md.
Aucune donnée inventée : un chiffre absent reste « — ». La barre « sûr » n'est jamais modifiée ici.
"""
import json, re, subprocess, sys, statistics, datetime as dt
from pathlib import Path

R = Path(__file__).resolve().parent.parent
REF_SEMAINE = "2026-12-10"      # semaine gelée de référence
SEM_COURANTE = "2026-12-17"
MODES = ("gb", "poc", "bot")


def jl(p, d=None):
    try:
        return json.loads((R / p).read_text(encoding="utf-8"))
    except Exception:
        return d


def sures(semaine):
    out = {}
    for m in MODES:
        rows = jl(f"data/runs/{semaine}/{m}.json", None)
        if rows is None:
            out[m] = {"sures": None, "total": None}
            continue
        out[m] = {"sures": sum(1 for r in rows if r.get("confidence") == "sur"), "total": len(rows)}
    return out


def semaine_courante():
    ws = sorted(p.name for p in (R / "data/runs").iterdir() if p.is_dir())
    return ws[-1] if ws else SEM_COURANTE


def file_et_delai(semaine):
    """Semaines ouvertes = semaine de référence (10/12) et suivantes."""
    proc = jl("data/processed.json", {})
    st = {"en_cours": 0, "termine": 0, "rejete": 0}
    delais = []
    for v in proc.values():
        if v.get("week") < REF_SEMAINE:
            continue
        st[v.get("status")] = st.get(v.get("status"), 0) + 1
        if v.get("status") == "termine" and v.get("published_at"):
            fin = (v.get("pc") or {}).get("date") or v.get("updated_at")
            try:
                a = dt.datetime.fromisoformat(v["published_at"].replace("Z", "+00:00")).date()
                b = dt.date.fromisoformat(fin)
                delais.append((b - a).days)
            except Exception:
                pass
    med = statistics.median(delais) if delais else None
    return st, med, len(delais)


def journal_passages():
    """Ajoute au journal les passages vus (snapshot actuel + historique git disponible)."""
    jp = R / "data/tableau_bord_passages.jsonl"
    vus = {}
    if jp.exists():
        for l in jp.read_text(encoding="utf-8").splitlines():
            try:
                o = json.loads(l); vus[(o["pc"], o["passage"])] = o
            except Exception:
                pass

    def ajoute(o):
        if not o or not o.get("passage") or not o.get("pc"):
            return
        k = (o["pc"], o["passage"])
        deja = vus.get(k)
        # 19/12 : l'alerte « régime prudent (anti-bot récent…) » et « sonde anti-bot réussie » contenaient « anti-bot » :
        # 14 passages « bloqués » le 18/12 pour 1 seul vrai blocage (verrou/youtube ab_n=1). Seuls les vrais blocages comptent.
        al = " ".join(a for a in (o.get("alertes") or []) if not a.startswith("régime prudent") and "réussie" not in a)
        if deja is not None:                       # ligne déjà stockée : on ne corrige que le drapeau anti-bot
            deja["antibot"] = ("anti-bot" in al or "bloque" in al)
            return
        vus[k] = {"pc": o["pc"], "passage": o["passage"], "traitees": o.get("traitees") or 0,
                  "ecartees": o.get("ecartees_sans_mode") or 0, "file_vue": o.get("file_vue"),
                  "antibot": ("anti-bot" in al or "bloque" in al)}
    for pc in ("pc-perso", "pc-lycee", "pc-boulot"):
        ajoute(jl(f"data/pcs/{pc}.json"))
        try:
            hs = subprocess.run(["git", "-C", str(R), "log", "--format=%H", "--", f"data/pcs/{pc}.json"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.split()
            for h in hs:
                s = subprocess.run(["git", "-C", str(R), "show", f"{h}:data/pcs/{pc}.json"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
                try:
                    ajoute(json.loads(s))
                except Exception:
                    pass
        except Exception:
            pass
    rows = sorted(vus.values(), key=lambda o: o["passage"])
    jp.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in rows) + "\n", encoding="utf-8")
    return rows


def pcs_par_jour(rows, jour):
    """jour = AAAA-MM-JJ (UTC du début de passage). Retourne {pc: (passages, lues, echecs_antibot)}."""
    out = {}
    for o in rows:
        if not o["passage"].startswith(jour):
            continue
        a = out.setdefault(o["pc"], [0, 0, 0])
        a[0] += 1; a[1] += o["traitees"]; a[2] += 1 if o["antibot"] else 0
    return out


def builds(semaine):
    t = (R / f"data/builds/{semaine}/_rapport.md")
    res = {}
    if not t.exists():
        return res
    mode = None
    for l in t.read_text(encoding="utf-8").splitlines():
        m = re.match(r"## (gb|poc|bot)\b", l)
        if m:
            mode = m.group(1)
        m = re.search(r"build_complet : (\d+) · build_partiel : (\d+) · pas_de_build : (\d+)", l)
        if m and mode:
            res[mode] = tuple(map(int, m.groups()))
    return res


def mesurer(tests=None):
    sem = semaine_courante()
    rows = journal_passages()
    hier = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
    auj = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    st, med, nd = file_et_delai(sem)
    fr = sem == REF_SEMAINE
    jours_vus = sorted({o["passage"][:10] for o in rows})
    b = builds(sem)
    return {
        "date": auj, "semaine": sem, "ref_semaine": REF_SEMAINE,
        "sures_ref": sures(REF_SEMAINE), "sures_courante": sures(sem), "sures_0312": sures("2026-12-03"),
        "file_courante": st, "delai_median_jours": med, "delai_n": nd,
        "pcs_hier": pcs_par_jour(rows, hier), "pcs_aujourdhui": pcs_par_jour(rows, auj),
        "jour_hier": hier, "jours_journal": jours_vus,
        "builds": b, "builds_ref": builds(REF_SEMAINE), "tests": tests,
    }


def taux(d):
    if not d or d.get("total") in (None, 0):
        return None
    return round(100 * d["sures"] / d["total"], 1)


def fmt(v, suf=""):
    return "—" if v is None else f"{v}{suf}"


def tendance(deb, auj, mieux="haut"):
    if deb is None or auj is None:
        return "— pas de donnée comparable"
    if auj == deb:
        return "= aucun progrès"
    bon = (auj > deb) if mieux == "haut" else (auj < deb)
    return ("▲ mieux" if bon else "▼ pire") + f" ({auj - deb:+g})"


def lignes(base, now):
    L = []
    for m in MODES:
        d, a = base["sures_ref"][m], now["sures_courante"][m]
        td, ta = taux(d), taux(a)
        L.append((f"Vidéos sûres {m.upper()} (%)",
                  f"{fmt(td,' %')} ({d['sures']}/{d['total']})" if td is not None else "— (aucune ligne)",
                  f"{fmt(ta,' %')} ({a['sures']}/{a['total']})" if ta is not None else "— (semaine 17/12 : aucune ligne classée)",
                  tendance(td, ta)))
    deb_f = base["file_courante"]["en_cours"]
    L.append(("File en cours (« en_cours », semaines ≥ 10/12)", fmt(deb_f), fmt(now["file_courante"]["en_cours"]),
              tendance(deb_f, now["file_courante"]["en_cours"], "bas")))
    deb_m = base["delai_median_jours"]
    L.append(("Délai médian publication → lecture (jours, vidéos terminées)", fmt(deb_m), fmt(now["delai_median_jours"]),
              tendance(deb_m, now["delai_median_jours"], "bas")))
    lues = lambda d: sum(v[1] for v in d.values()) if d else 0
    ab = lambda d: sum(v[2] for v in d.values()) if d else 0
    pa = lambda d: sum(v[0] for v in d.values()) if d else 0
    L.append(("Vidéos lues par jour (3 PC, dernier jour complet UTC)", fmt(base["lues_jour"]), fmt(lues(now["pcs_hier"])) + f" ({now['jour_hier']})",
              tendance(base["lues_jour"], lues(now["pcs_hier"]))))
    L.append(("Passages avec blocage anti-bot (dernier jour complet UTC)", fmt(base["antibot_jour"]), fmt(ab(now["pcs_hier"])) + f" ({now['jour_hier']})",
              tendance(base["antibot_jour"], ab(now["pcs_hier"]), "bas")))
    bb = base["builds"].get("gb"); nb = now["builds"].get("gb")
    L.append(("Builds GB complets / lignes (sem. 10/12 vs sem. courante)", fmt(bb[0]) + f" / {sum(bb)}" if bb else "—",
              fmt(nb[0]) + f" / {sum(nb)}" if nb else "— (aucun build cette semaine)", tendance(bb[0] if bb else None, nb[0] if nb else None)))
    tb, tn = base.get("tests"), now.get("tests")
    L.append(("Tests pytest (échecs)", fmt(tb), fmt(tn), tendance(tb, tn, "bas") if isinstance(tb, int) and isinstance(tn, int) else "— (à relancer)"))
    return L


def ecrire(base, now):
    L = lignes(base, now)
    s = [f"# Tableau de bord — mis à jour le {now['date']} (UTC)", "",
         "Colonne « Début » = base figée du 17/12 (référence : semaine 10/12 gelée). « Aujourd'hui » = semaine "
         f"{now['semaine']} en cours. Aucun maquillage : « = aucun progrès » ou « ▼ pire » sont affichés tels quels ; "
         "la barre « sûr » n'est jamais assouplie.", "",
         "| Indicateur | Début (17/12) | Aujourd'hui | Tendance |", "|---|---|---|---|"]
    for a in L:
        s.append("| " + " | ".join(a) + " |")
    s += ["", "## Par PC (UTC)", "", "| PC | Passages | Vidéos lues | Passages anti-bot |", "|---|---|---|---|"]
    for jour, d in ((now["jour_hier"], now["pcs_hier"]), (now["date"], now["pcs_aujourdhui"])):
        for pc in ("pc-perso", "pc-lycee", "pc-boulot"):
            v = d.get(pc, [0, 0, 0])
            s.append(f"| {pc} ({jour}) | {v[0]} | {v[1]} | {v[2]} |")
    s += ["", "## Historique des taux « sûr » (référence)", "",
          f"- Semaine 03/12 : GB {now['sures_0312']['gb']['sures']}/{now['sures_0312']['gb']['total']}, POC {now['sures_0312']['poc']['sures']}/{now['sures_0312']['poc']['total']}, BOT {now['sures_0312']['bot']['sures']}/{now['sures_0312']['bot']['total']}",
          f"- Semaine 10/12 (gelée) : GB {now['sures_ref']['gb']['sures']}/{now['sures_ref']['gb']['total']}, POC {now['sures_ref']['poc']['sures']}/{now['sures_ref']['poc']['total']}, BOT : aucune ligne",
          "", "## Limites de mesure", "",
          f"- Journal des passages PC commencé le {now['jours_journal'][0] if now['jours_journal'] else '—'} (clone git court) : les lectures/jour d'avant ne sont pas reconstituables.",
          "- Délai = date de fin (`pc.date` ou `updated_at`) − date de publication, en jours entiers ; vidéos « termine » des semaines ≥ 10/12.",
          "- Tests : base 17/12 mesurée en session cloud (900 passés après correction de test_subprocess_utf8 ; le contrôle de 08h35 en voyait 2, autres tests). Valeur donnée par `--tests` (le contrôle du jeudi lance pytest), sinon reprise de la dernière mesure.",
          "- Jours à faible activité (PC perso éteint jusqu'au 18/12) : à lire en tenant compte du réseau de PC.", ""]
    (R / "docs/TABLEAU_DE_BORD.md").write_text("\n".join(s), encoding="utf-8")


def main():
    args = sys.argv[1:]
    tests = None
    if "--tests" in args:
        txt = args[args.index("--tests") + 1]
        m = re.search(r"(\d+)\s*(?:échecs?|failed)", txt)
        tests = int(m.group(1)) if m else None
    hist = R / "data/tableau_bord_historique.jsonl"
    if tests is None and hist.exists():
        for l in reversed(hist.read_text(encoding="utf-8").splitlines()):
            try:
                t = json.loads(l).get("tests")
            except Exception:
                continue
            if isinstance(t, int):
                tests = t; break
    now = mesurer(tests)
    bp = R / "data/tableau_bord_base.json"
    if "--base" in args or not bp.exists():
        base = {k: now[k] for k in ("semaine", "ref_semaine", "sures_ref", "file_courante", "delai_median_jours", "tests")}
        base["builds"] = now["builds_ref"]
        base["date_base"] = now["date"]
        veille = now["pcs_hier"]
        base["lues_jour"] = sum(v[1] for v in veille.values()) if veille else None
        base["antibot_jour"] = sum(v[2] for v in veille.values()) if veille else None
        base["lues_jour_note"] = f"jour {now['jour_hier']} (UTC), 3 PC ; données git partielles avant le 16/12 18h"
        bp.write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding="utf-8")
    base = json.loads(bp.read_text(encoding="utf-8"))
    with hist.open("a", encoding="utf-8") as f:
        f.write(json.dumps({k: now[k] for k in ("date", "semaine", "sures_courante", "file_courante", "delai_median_jours", "pcs_aujourdhui", "builds", "tests")}, ensure_ascii=False) + "\n")
    ecrire(base, now)
    print((R / "docs/TABLEAU_DE_BORD.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
