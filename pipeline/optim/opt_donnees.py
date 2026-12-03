"""Construction du monde de combat à partir de `data/db/`, de `pipeline/config/optim.json` et du relevé de rotation (SPEC_OPTIM §1, §1 bis)."""
import json
import os
import re
from datetime import datetime

from opt_moteur import Action, Buff, Monde, HYP_DEFAUT, UNITES_BRIS, UNITES_ACCUM

SLOTS = ("core_attack", "skill_1", "skill_2", "support", "qte", "ultimate")
CATS_SLOT = {"core_attack": ("principale",), "skill_1": ("base",), "skill_2": ("base",), "support": ("soutien",), "qte": ("qte",),
             "ultimate": ("ultime",)}
STAT_TEXTE = {"attack": "attack", "max hp": "max_hp", "hp": "max_hp", "defense": "defense"}


def charger(root, nom):
    with open(os.path.join(root, "data", "db", nom + ".json"), encoding="utf-8") as f:
        return json.load(f)


def config(root):
    with open(os.path.join(root, "pipeline", "config", "optim.json"), encoding="utf-8") as f:
        return json.load(f)


def _max_pct(texte):
    """Somme des multiplicateurs maximaux (« Damage: 1076-1614% » → 16,14 ; « Stage 1 Damage: … » additionnés)."""
    tot = 0.0
    for m in re.finditer(r"Damage:\s*([\d.]+)(?:\s*-\s*([\d.]+))?%", texte or ""):
        tot += float(m.group(2) or m.group(1)) / 100
    return tot


def _stat(texte):
    m = re.search(r"of (?:the )?user's (Max HP|HP|Attack|Defense)", texte or "", re.I)
    return STAT_TEXTE.get(m.group(1).lower(), "attack") if m else "attack"


def analyser_chasseur(h):
    """Actions d'un chasseur depuis `effects_text_en` (multiplicateur max = A10 / niveau max, recharge, Bris, accumulation)."""
    out, normale, stat = {}, 0.0, "attack"
    for s in h.get("skills", []):
        txt = s.get("effects_text_en") or ""
        if s["type"] == "basic_attack":
            normale, stat = _max_pct(txt), _stat(txt)
            continue
        if s["type"] not in SLOTS:
            continue
        b = re.search(r"(weak|medium|heavy|almighty) Break damage", txt, re.I)
        a = re.search(r"(Weak|Medium|Heavy) Elemental Accumulation", txt)
        cats = list(CATS_SLOT[s["type"]]) + (["bris"] if b else [])
        out[s["type"]] = {"mult": _max_pct(txt), "cd": s.get("cooldown") or (20.0 if s["type"] == "qte" else 0.0),
                          "bris": UNITES_BRIS[b.group(1).lower()] if b else 0, "accum": UNITES_ACCUM[a.group(1).lower()] if a else 0,
                          "cats": cats, "stat": _stat(txt)}
    return {"actions": out, "normale": normale, "stat": stat, "classe": h.get("class"), "role": h.get("role"),
            "element": h.get("element"), "sortie": h.get("release_date_en")}


def date_sortie(s):
    try:
        return datetime.strptime(s, "%d %B %Y").date().isoformat()
    except (TypeError, ValueError):
        return None


def roles(equipe, infos):
    """Rôle de chaque chasseur pour porter les sets : briseur (plus de Bris), accumulateur (accumulation), soutien (le reste)."""
    r, libres = {}, list(equipe)
    bris = sorted(libres, key=lambda c: -sum(a["bris"] for a in infos[c]["actions"].values()))
    if bris and sum(a["bris"] for a in infos[bris[0]]["actions"].values()) > 0:
        r["briseur"] = bris[0]
        libres.remove(bris[0])
    acc = [c for c in libres if sum(a["accum"] for a in infos[c]["actions"].values()) > 0]
    if acc:
        r["accumulateur"] = acc[0]
        libres.remove(acc[0])
    sout = [c for c in libres if infos[c]["role"] == "supporter"] or libres
    if sout:
        r["soutien"] = sout[0]
    return r


def options_ombres(root):
    """Options du levier `ombre-chef` lues dans shadows.json (effet de chef à toute l'équipe, valeur après patch si présente)."""
    motifs = [(r"Defense Penetration", "penetration"), (r"Critical Hit damage", "crit_degats"), (r"Critical Hit Rate", "crit_taux"),
              (r"Basic Skill Damage", "cat:base"), (r"Ultimate Skill Damage", "cat:ultime"), (r"Core Attack Damage", "cat:principale"),
              (r"Dark damage", "degats_dark"), (r"Attack", "degats")]
    opts = []
    for s in charger(root, "shadows"):
        l = s.get("leader_skill_by_rank") or {}
        if not l:
            continue
        top = list(l.values())[-1]
        txt = top.get("text") or ""
        v = top.get("value_after_patch_22_10") or top.get("value")
        if v is None:
            m = re.search(r"([\d.]+)%", txt)
            v = float(m.group(1)) if m else 0.0
        effets = []
        for motif, gr in motifs:
            if re.search(motif, txt, re.I):
                effets.append({"groupe": gr, "valeur": float(v) / 100})
                if gr != "degats":
                    break
        opts.append({"id": s["id"], "effets": effets, "texte": txt})
    return opts


_ANIMS = {}


def animations_mesurees(root, cfg_mode):
    """Durées d'animation mesurées par le relevé de rotation (v12, `data/rotations/<semaine>/_animations_bot.json`) sur les vidéos de base et
    de validation : médiane par bouton (skill_1, skill_2, ultimate, sjw_…), seulement si au moins `min_mesures` mesures. [À VÉRIFIER] : la
    méthode de mesure est une hypothèse. Retourne {} si absent ou désactivé."""
    reglage = cfg_mode.get("animations_mesurees") or {}
    if not reglage.get("actif", True):
        return {}
    sem = cfg_mode["semaine_donnees"]
    cle = (root, sem)
    if cle not in _ANIMS:
        f = os.path.join(root, "data", "rotations", sem, "_animations_bot.json")
        doc = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
        vids = [cfg_mode["base"]["video_id"]] + [v["video_id"] for v in cfg_mode.get("validation", [])]
        par_slot = {}
        for v in vids:
            for mesures in ((doc.get(v) or {}).get("runs") or {}).values():
                for x in mesures:
                    if x.get("anim_s") is not None:
                        par_slot.setdefault(x["slot"], []).append(x["anim_s"])
        mini = reglage.get("min_mesures", 3)
        _ANIMS[cle] = {sl: sorted(v)[len(v) // 2] if len(v) % 2 else (sorted(v)[len(v) // 2 - 1] + sorted(v)[len(v) // 2]) / 2
                       for sl, v in par_slot.items() if len(v) >= mini}
    return _ANIMS[cle]


def construire(root, cfg_mode, equipe, choix=None, hyp=None, infos=None, mc=None):
    """Monde de combat pour `equipe` (3 chasseurs) et le choix d'option de chaque levier. `mc` : facteurs de stats tirés au Monte Carlo."""
    choix = dict(choix or {})
    h = dict(HYP_DEFAUT)
    for k, v in cfg_mode["hypotheses"].items():
        h[k] = v["valeur"]
    h.update(hyp or {})
    infos = infos or {}
    leviers = {l["id"]: l for l in cfg_mode["leviers"]}
    opt = {}
    for lid, l in leviers.items():
        if l["statut"] != "variable":
            continue
        options = l["options"] if isinstance(l["options"], list) else options_ombres(root)
        o_id = choix.get(lid, l["base"])
        opt[lid] = next((o for o in options if o["id"] == o_id), options[0])
    anim_mult = h.get("anim_facteur", 1.0) * opt.get("vitesse-gemmes", {}).get("anim_mult", 1.0)
    acteurs, actions, buffs = {}, {}, []
    mesurees = animations_mesurees(root, cfg_mode)
    s = cfg_mode["sjw"]
    acteurs["sjw"] = {"p": 1.0, "normale": s["normale"] / h["chaine_normale"]}
    for a in s["actions"]:
        slot = a["slot"].replace("sjw_", "")
        m_anim = mesurees.get(a["slot"])
        actions["sjw:" + slot] = Action("sjw:" + slot, "sjw", slot, a["mult"], a["cd"], (m_anim if m_anim is not None else a["anim"]) * anim_mult,
                                        UNITES_BRIS.get(a.get("bris"), 0), 0, a["cats"] + (["bris"] if a.get("bris") else []),
                                        source="hypothese" + (" ; animation mesurée [à vérifier]" if m_anim is not None else ""))
    for c in equipe:
        i = infos[c]
        fs = (mc or {}).get(c, 1.0) * h.get("stats", 1.0)
        conv = {"attack": 1.0, "max_hp": h["stat_max_hp"], "defense": h["stat_defense"]}
        acteurs[c] = {"p": fs, "normale": i["normale"] * conv[i["stat"]] / h["chaine_normale"]}
        for slot, a in i["actions"].items():
            m_anim = mesurees.get(slot)
            anim = (m_anim if m_anim is not None else h.get("anim_defaut", 1.0) * (1.6 if slot == "ultimate" else 1.0)) * anim_mult
            actions[f"{c}:{slot}"] = Action(f"{c}:{slot}", c, slot, a["mult"] * conv[a["stat"]], a["cd"], anim, a["bris"], a["accum"], a["cats"],
                                            entree=slot in ("support", "qte"), source="data/db/hunters.json")
    if not opt.get("remanent", {}).get("sans_remanent"):
        r = cfg_mode["remanent"]
        actions["remanent"] = Action("remanent", "*", "remanent", r["mult"], 0, r["anim"] * anim_mult, UNITES_BRIS[r["bris"]], 0, ["remanent", "bris"],
                                     dispo=r["dispo"], unique=True, source=r["source"])
    # buffs : sets selon les rôles, chasseurs, ombre chef, faiblesse
    rl = roles(equipe, infos)
    rl["sjw"] = "sjw"
    sets = opt.get("sets-roles", {}).get("sets", {})
    for role, set_id in sets.items():
        porteur = rl.get(role)
        if not porteur:
            continue
        for b in cfg_mode["sets"].get(set_id, []):
            cond = b.get("condition")
            if cond == "porteur_sjw_ou_striker" and porteur != "sjw" and infos.get(porteur, {}).get("classe") != "Striker":
                continue
            if cond == "porteur_briseur" and role != "briseur" and porteur != "sjw":
                continue
            if cond == "porteur_accumulateur" and role != "accumulateur" and porteur != "sjw":
                continue
            buffs.append(Buff(b.get("meme_que", b["id"]), b["groupe"], b["valeur"], b.get("duree"), b.get("cible", "equipe"),
                              b.get("declencheur", "debut"), porteur, b.get("reactivation", 0), b["source"]))
            if role == "briseur" and b["id"] == "arrogance-bris":
                pass
        if set_id == "set-of-glorious-arrogance":
            h["bris_efficacite"] = dict(h.get("bris_efficacite") or {}, **{porteur: 0.30})
    tout_element = all(infos[c]["element"] == cfg_mode["element"] for c in equipe)
    for c in equipe:
        for b in cfg_mode["buffs_chasseurs"].get(c, []):
            if b.get("condition") == "equipe_tout_element" and not tout_element:
                continue
            buffs.append(Buff(b["id"], b["groupe"], b["valeur"], b.get("duree"), b.get("cible", "equipe"), b.get("declencheur", "debut"), c,
                              b.get("reactivation", 0), b["source"]))
    for e in opt.get("ombre-chef", {}).get("effets", []):
        gr = e["groupe"]
        if gr == "degats_dark":
            if not tout_element:
                continue
            gr = "degats"
        buffs.append(Buff("ombre-chef-" + gr, gr, e["valeur"], None, "equipe", "debut", None, 0, "shadows.json"))
    if not cfg_mode.get("faiblesse_boss", {}).get("valeur", True):
        buffs = [b for b in buffs if b.groupe != "cat:faiblesse"]
    else:
        for a in actions.values():
            a.cats = tuple(a.cats) + ("faiblesse",)
    return Monde(acteurs, actions, buffs, h), opt, rl


def infos_chasseurs(root, cfg_mode):
    """{id: infos} des chasseurs de l'élément autorisé (sortis avant la date limite, ou tous si `inclure_sorties_apres`)."""
    out = {}
    for h in charger(root, "hunters"):
        if h.get("element") != cfg_mode["element"]:
            continue
        i = analyser_chasseur(h)
        d = date_sortie(i["sortie"])
        i["apres_semaine"] = bool(d and d > cfg_mode["date_limite_chasseurs"])
        if i["apres_semaine"] and not cfg_mode.get("inclure_sorties_apres"):
            continue
        out[h["id"]] = i
    return out


def sequence_base(root, cfg_mode, video_id, equipe):
    """Séquence mesurée : [(action, 0, t_jeu)] depuis le relevé de rotation. t_jeu = `t_game` lu, sinon interpolé sur `t_run`.
    Chasseur « inconnu » : relais supposés dans `ordre_relais` (hypothèse). Retourne (séquence, notes)."""
    sem = cfg_mode["semaine_donnees"]
    p = os.path.join(root, "data", "rotations", sem, "bot", video_id + ".json")
    notes = []
    if not os.path.exists(p):
        return None, [f"relevé de rotation absent : {p}"]
    run = json.load(open(p, encoding="utf-8"))["runs"][0]
    ev = run["events"]
    pts = [(e["t_run"], e["t_game"]) for e in ev if e.get("t_game") is not None]
    if len(pts) < 2:
        return None, ["relevé sans temps de jeu (t_game) : rejeu impossible"]
    pts.sort()

    def t_jeu(e):
        if e.get("t_game") is not None:
            return e["t_game"]
        x = e["t_run"]
        for (a, ta), (b, tb) in zip(pts, pts[1:]):
            if a <= x <= b:
                return ta + (tb - ta) * (x - a) / (b - a) if b > a else ta
        (a, ta), (b, tb) = (pts[0], pts[1]) if x < pts[0][0] else (pts[-2], pts[-1])
        pente = (tb - ta) / (b - a) if b > a else 1.0
        return max(0.0, ta + pente * (x - a))
    ordre = [c for c in cfg_mode["ordre_relais"]["valeur"] if c == "sjw" or c in equipe]
    ordre = ["sjw"] + [c for c in equipe]
    actif, seq = "sjw", []
    for e in sorted(ev, key=t_jeu):
        t = round(t_jeu(e), 3)
        sl = e["slot"]
        if sl == "tag":
            actif = ordre[(ordre.index(actif) + 1) % len(ordre)]
            seq.append((("relais", actif), 0.0, t))
        elif sl.startswith("sjw_"):
            seq.append(("sjw:" + sl[4:], 0.0, t))
            actif = "sjw"
        else:
            if actif == "sjw":
                actif = ordre[1]
                notes.append(f"{sl} à {t} s alors que SJW est actif : relais implicite vers {actif}")
            seq.append((f"{actif}:{sl}", 0.0, t))
    interp = sum(1 for e in ev if e.get("t_game") is None)
    if interp:
        notes.append(f"{interp} instant(s) sur {len(ev)} interpolé(s) depuis le temps vidéo")
    return seq, notes
