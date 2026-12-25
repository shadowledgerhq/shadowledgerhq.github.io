"""SPEC v30 §4.1 : élément d'une run GB / POC (Light, Fire, Water, Wind, Dark) et distinction des groupes / équipes.

Sources de l'élément d'une run, dans cet ordre (l'écran prime sur le titre) :
 1. chasseurs vus à l'écran : `detail.hunter_ids` (identifiants de `data/db/hunters.json` : (a) build `sûr` de l'étape 2 de la même run,
    sinon (b) portraits des 6 lignes « Hunter Rank » du Results, `hunters_results.py`) -> élément majoritaire ; sinon, sans identité,
    `detail.elements_hud` (couleur des losanges du HUD, `elements_hud.py`) -> élément strictement majoritaire (≥ 2 losanges, ≥ 2 images) ;
 2. titre qui cite UN seul élément, vidéo à UNE seule run filmée du mode ;
 3. titre qui cite 2 éléments, vidéo à 2 runs filmées : chaque élément du titre va à la run dont les chasseurs l'ont ; si une seule
    run est lue à l'écran (et son élément figure dans le titre), l'autre reçoit l'élément restant.
Écran et titre en contradiction : `_contradiction`, la ligne passe `a_verifier`."""
import json
import re
import unicodedata
from pathlib import Path

import elements_hud
from collections import Counter

ELEMENTS = ("light", "fire", "water", "wind", "dark")
FR = {"light": "Lumière", "fire": "Feu", "water": "Eau", "wind": "Vent", "dark": "Ténèbres"}
EN = {"light": "Light", "fire": "Fire", "water": "Water", "wind": "Wind", "dark": "Dark"}
SOURCES_TEXTE = ("titre", "description", "sous-titres")
NOTE_CONTRADICTION = "élément du titre contredit par l'écran"
_HANGUL = "가-힣"


def _sans_accents(t):
    sans = "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn")
    return unicodedata.normalize("NFC", sans).lower()          # NFC : les syllabes coréennes redeviennent un seul caractère


def _motif(mot):
    """v31 : un mot d'UN seul caractère (빛 불 물 光 火 水 風 闇) ne compte que isolé : bordé par un début / une fin de titre, une espace,
    une ponctuation ou un chiffre (`水篠旬`, `괴물`, `화상` : aucun élément ; `석상 불 160` : fire). Les mots plus longs (바람, 암흑, mots
    latins) gardent la règle précédente (mot latin entier ; sous-chaîne pour le CJK)."""
    m = _sans_accents(mot)
    if len(m) == 1 and not re.fullmatch(r"[a-z]", m):
        return rf"(?<![^\W\d_]){re.escape(m)}(?![^\W\d_])"       # isolé : pas de lettre (hangul, kana, kanji…) accolée ; chiffres et ponctuation permis
    if re.fullmatch(r"[a-z]+", m):
        return rf"(?<![a-z]){m}(?![a-z])"
    return re.escape(m)


def elements_du_titre(titre, config):
    """Éléments cités par le titre, dans l'ordre d'apparition (sans doublon). Mots : `config.elements_titre` (sans accents ni casse)."""
    t = _sans_accents(titre)
    trouves = []
    for el, mots in ((config or {}).get("elements_titre") or {}).items():
        if el.startswith("_"):
            continue
        pos = [m.start() for mot in mots for m in re.finditer(_motif(mot), t)]
        if pos:
            trouves.append((min(pos), el))
    return [el for _, el in sorted(trouves)]


def element_majoritaire(ids, hunters):
    """Élément le plus fréquent parmi les chasseurs vus (`hunters` : {id: élément}) ; égalité ou rien -> None."""
    c = Counter(hunters.get(i) for i in (ids or []) if hunters.get(i))
    if not c:
        return None
    (el, n), *reste = c.most_common()
    return el if not reste or reste[0][1] < n else None


def charger_builds(racine_data, week):
    """v31 (a) : builds de l'étape 2 de la semaine, `sûrs` : [(mode, video_id, t_result, [ids de chasseurs])]."""
    sortie = []
    for f in sorted((Path(racine_data) / "builds" / week).glob("*/*.json")):
        try:
            b = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        ids = [h.get("id") for h in b.get("hunters") or [] if h.get("id")]
        if b.get("confidence") == "sur" and ids and b.get("status") != "pas_de_build":
            sortie.append((b.get("mode"), b.get("video_id"), b.get("t_result"), ids))
    return sortie


def ids_du_build(builds, r, delai=10):
    """Identifiants des chasseurs du build `sûr` de la même run (même vidéo et même mode ; `t_result` à `delai` s du `t` de la run, ou
    seul build de la vidéo pour une seule run) ; [] sinon."""
    memes = [b for b in builds or [] if b[0] == r["mode"] and b[1] == r["video_id"]]
    proches = [b for b in memes if b[2] is not None and r.get("t") is not None and abs(b[2] - r["t"]) <= delai]
    return (proches or (memes if len(memes) == 1 else [(None, None, None, [])]))[0][3]


def _filmee(r):
    return (r.get("score_source") not in SOURCES_TEXTE
            and (r.get("score_source") != "record" or (r.get("detail") or {}).get("damage_source") == "accueil")   # 06/12 : run de l'accueil GB attribuée par le titre (WERAD)
            and not (r.get("detail") or {}).get("texte_miniature"))      # v34 : le texte d'une miniature n'est pas une run filmée


def element_par_score_du_titre(titre, run, config):
    """Titre qui cite plusieurs éléments pour UNE seule run filmée (« Dark 97.2T 205RC + Fire … 83.4T 202RC ») : le segment de chaque
    élément (jusqu'au suivant) est lu ; l'élément dont le segment contient le RC de la run (mot entier suivi de « RC ») gagne, à condition
    qu'il soit seul. Sinon None. Supposé (source `titre`), jamais `sûr` à lui seul au sens écran."""
    rc = run.get("score")
    if not isinstance(rc, (int, float)) or rc != int(rc):
        return None
    t = _sans_accents(titre)
    marques = []
    for el, mots in ((config or {}).get("elements_titre") or {}).items():
        if el.startswith("_"):
            continue
        marques += [(m.start(), el) for mot in mots for m in re.finditer(_motif(mot), t)]
    marques.sort()
    gagnants = set()
    for i, (pos, el) in enumerate(marques):
        fin = marques[i + 1][0] if i + 1 < len(marques) else len(t)
        if re.search(rf"(?<!\d){int(rc)}\s*rc", t[pos:fin]):
            gagnants.add(el)
    return next(iter(gagnants)) if len(gagnants) == 1 else None


def annoter(runs, titres, config, hunters, builds=None):
    """GB et POC : renseigne `element`, `element_source` (`ecran` | `titre` | `titre+ecran` | None) et `_contradiction` (+ note) sur
    les runs FILMÉES de chaque vidéo. `titres` : {video_id: titre} ; `builds` : `charger_builds`. Modifie `runs` en place.
    Priorité : `hunter_ids` (build sûr, sinon portraits du Results) > `elements_hud` > titre."""
    par_video = {}
    for r in runs:
        r.setdefault("element", None)
        r.setdefault("element_source", None)
        if r["mode"] in ("gb", "poc") and _filmee(r):
            par_video.setdefault(r["video_id"], []).append(r)
    for vid, rs in par_video.items():
        tit_video = elements_du_titre(titres.get(vid, ""), config)
        tit = tit_video
        for r in rs:
            tit = [] if _poc_refonte(r) else tit_video      # POC refonte : le titre ne donne plus l'élément de la run ni ne le contredit
            ids = ids_du_build(builds, r) or (r.get("detail") or {}).get("hunter_ids")
            if ids:
                r["detail"] = {**(r.get("detail") or {}), "hunter_ids": list(ids)}
            el = element_majoritaire(ids, hunters) or elements_hud.element_de_la_run((r.get("detail") or {}).get("elements_hud_images") or [])
            if el:
                r["element"], r["element_source"] = el, "ecran"
                douteux = el in ((config.get("elements_hud") or {}).get("non_fiables_avant_relecture") or []) and not ids      # v54 : teinte water/dark de l'ancienne plage
                if tit and el not in tit and douteux:
                    r["element"], r["element_source"] = None, None       # ni preuve ni contradiction : la vidéo sera relue
                elif tit and el not in tit:
                    r["_contradiction"] = True
                    if NOTE_CONTRADICTION not in r["notes"]:
                        r["notes"].append(NOTE_CONTRADICTION)
                elif tit:
                    r["element_source"] = "titre+ecran"
        tit = tit_video
        rs = [r for r in rs if not _poc_refonte(r)]
        libres = [r for r in rs if r["element"] is None]
        if len(tit) == 1 and len(rs) == 1 and libres:
            libres[0]["element"], libres[0]["element_source"] = tit[0], "titre"
        elif len(tit) >= 2 and len(rs) == 1 and libres:
            el = element_par_score_du_titre(titres.get(vid, ""), libres[0], config)
            if el:
                libres[0]["element"], libres[0]["element_source"] = el, "titre"
        if len(tit) == 2 and len(rs) == 2 and len(libres) == 2:     # 25/12 (qKZfD0KWuQY « 水200+暗216RC ») : RC cité à côté d'un élément
            for r in libres:
                el = element_par_score_du_titre(titres.get(vid, ""), r, config)
                if el:
                    r["element"], r["element_source"] = el, "titre"
            libres = [r for r in rs if r["element"] is None]
            if len(libres) == 1 and rs[0]["element"] == rs[1]["element"]:
                libres = []
        if len(tit) == 2 and len(rs) == 2 and len(libres) == 1:
            connu = next(r["element"] for r in rs if r is not libres[0])
            if connu in tit:
                libres[0]["element"] = next(e for e in tit if e != connu)
                libres[0]["element_source"] = "titre" if next(r for r in rs if r is not libres[0])["element_source"] == "titre" else "titre+ecran"


NOTE_FAIBLESSE = "autre semaine probable : élément {el} hors des faiblesses du boss ({faibles})"


def controler_faiblesses(runs, week, config):
    """v54 : GB. Le boss a 2 éléments de faiblesse par semaine (écran « Recommended Element », relevé d'Alexis ; `config.gb.faiblesses_boss[semaine]`) et
    les joueurs alignent une équipe de chaque. Une run FILMÉE dont l'élément, lu sur les persos à l'écran, n'en fait pas partie est probablement
    d'une autre semaine : `_contradiction` (jamais `sûr`) + note. Élément du titre seul, inconnu, ou semaine non configurée : aucun effet."""
    faibles = (((config or {}).get("gb") or {}).get("faiblesses_boss") or {}).get(week)
    if not faibles or not faibles.get("elements"):
        return
    liste = faibles["elements"]
    for r in runs:
        el = r.get("element")
        if r.get("mode") != "gb" or not el or "ecran" not in (r.get("element_source") or "") or el in liste:
            continue
        if el in ((config.get("elements_hud") or {}).get("non_fiables_avant_relecture") or []) and not (r.get("detail") or {}).get("hunter_ids"):
            continue            # étiquette water/dark du HUD lue avec l'ancienne plage de teinte (Ténèbres lu « Eau ») : pas une preuve
        r["_contradiction"] = True
        note = NOTE_FAIBLESSE.format(el=el, faibles=" / ".join(liste))
        if note not in r["notes"]:
            r["notes"].append(note)


NOTE_AUTRE_MODE = "autre mode probable : le titre cite « {mot} » (preuve d'écran manquante, à vérifier)"


def controler_mode_titre(runs, titres, config):
    """Run POC dont le titre cite un autre mode du jeu (`config.poc.autres_modes_titre`, ex. « Deep Containment Zone », mode à 4 chasseurs
    contre Igris/Kargalgan, source : notes Netmarble de la base). Un titre n'est pas une preuve d'écran : pas de rejet, seulement
    `_contradiction` (jamais `sûr`) + note, jusqu'à une preuve d'écran."""
    mots = ((config or {}).get("poc") or {}).get("autres_modes_titre") or []
    for r in runs:
        if r.get("mode") != "poc":
            continue
        t = (titres.get(r["video_id"]) or "").lower()
        mot = next((m for m in mots if m.lower() in t), None)
        if mot:
            r["_contradiction"] = True
            note = NOTE_AUTRE_MODE.format(mot=mot)
            if note not in r["notes"]:
                r["notes"].append(note)


def refonte_poc(week, config):
    """Refonte du POC (19/11/2026) : vrai pour la semaine `config.poc_refonte.semaine_debut` et les suivantes (dates ISO comparées en texte)."""
    debut = ((config or {}).get("poc_refonte") or {}).get("semaine_debut")
    return bool(debut and week and week >= debut)


def _poc_refonte(r):
    return r.get("mode") == "poc" and bool(r.get("_refonte"))


def hunters_de(r):
    return set((r.get("detail") or {}).get("hunter_ids") or [])


def distinctes(a, b):
    """Deux runs d'un même joueur sont-elles de groupes / équipes différents ? `oui`, `non` ou `peut` (une équipe connue, l'autre non :
    additionnées mais ligne `a_verifier`, comportement v18 inchangé). Un chasseur commun vu à l'écran = même groupe, sans exception."""
    ha, hb = hunters_de(a), hunters_de(b)
    ta, tb = a.get("team"), b.get("team")
    if _poc_refonte(a) and _poc_refonte(b):
        # POC après la refonte du 19/11 : plus de restriction d'élément, donc ni l'élément ni le titre ne distinguent les équipes. Le
        # numéro d'équipe lu à l'écran (« Tier N Team M ») tranche, même avec un chasseur commun (alerte à part, `builds`) ; équipes
        # non lues : un chasseur commun = même équipe (prudent), une seule équipe lue = « peut ».
        if ta in (1, 2) and tb in (1, 2):
            return "oui" if ta != tb else "non"
        if ha & hb:
            return "non"
        return "peut" if (ta in (1, 2)) != (tb in (1, 2)) else "non"
    if ha & hb:
        return "non"
    if ta in (1, 2) and tb in (1, 2):
        return "oui" if ta != tb else "non"
    ea, eb = a.get("element"), b.get("element")
    if ea and eb:
        return "oui" if ea != eb else "non"
    if (ta in (1, 2)) != (tb in (1, 2)):
        return "peut"
    return "non"


def note_distinction(a, b):
    """Note de ligne quand deux runs sont distinguées par l'élément (pas par le numéro d'équipe lu), sinon None."""
    if a.get("team") in (1, 2) and b.get("team") in (1, 2):
        return None
    sources = {a.get("element_source"), b.get("element_source")}
    if sources == {"ecran"}:
        return "groupes distingués par les chasseurs"
    if sources == {"titre"}:
        return f"groupes distingués par le titre ({EN[a['element']]} / {EN[b['element']]})"
    if None in sources:
        return None
    return "élément associé titre + chasseurs"
