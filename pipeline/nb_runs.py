"""23/12 (Alexis) : une vidéo GB montre-t-elle 1 run ou 2 ? Signaux indépendants recoupés ; une annonce de 2 runs avec une seule lue est
signalée (ligne jamais « sûr »). Aucune valeur de score n'est déduite de ces signaux.

Signaux (par vidéo) :
- `ecrans`   : écrans Results distincts lus (RC et dégâts différents ; à 60 s ou moins, les deux lectures `sûr`) ;
- `total_rc` : le titre annonce un RC impossible en une seule run (>= `gb.rc_total_min`, ex. « RC: 405 ») ;
- `somme`    : le titre annonce un total de dégâts égal à la somme de deux autres (« 13.21T … 6.99T + 6.22T ») ;
- `chapitres`: les chapitres de la description nomment deux éléments (« Dark » puis « Light ») ou deux RC de run ;
- `titre`    : le titre nomme deux éléments.
Limite connue : sans aucun de ces signaux, l'absence d'une 2e run ne peut pas être prouvée (verdict `1`, jamais « certain »)."""
import re

import elements

RC_TOTAL_MIN = 260          # la plus forte run GB observée est 209 (semaines 26/11 au 17/12)
RC_RUN_MIN = 100            # sous ce RC, un nombre suivi de « RC » ou un Results isolé ne compte pas comme une run
_RC = re.compile(r"(?<![\d.,])(\d{3})\s*RC(?![A-Za-z])|(?<![A-Za-z])RC\s*[:=]?\s*(\d{3})(?![\d.,])", re.IGNORECASE)
_DEGATS = re.compile(r"(?<![A-Za-z0-9.,])(\d+(?:[.,]\d+)?)\s*T(?![A-Za-z])")


def rc_annonces(texte):
    return [int(a or b) for a, b in _RC.findall(texte or "")]


def somme_de_degats(titre):
    """Vrai si l'un des dégâts `…T` du titre est la somme de deux autres (à 0,02 T près)."""
    v = [float(x.replace(",", ".")) for x in _DEGATS.findall(titre or "")]
    return any(abs(v[i] - v[j] - v[k]) <= 0.02 + 1e-9
               for i in range(len(v)) for j in range(len(v)) for k in range(j + 1, len(v))
               if i not in (j, k) and min(v[j], v[k]) > 0.3)


def ecrans_distincts(lectures):
    """Runs distinctes lues sur des écrans Results d'UNE vidéo : [(t, rc, dégâts)]. Même run si même RC ou mêmes dégâts ; à 60 s ou
    moins d'écart, deux lectures ne font deux runs que si elles sont toutes les deux `sûr` (ex. deux écrans montés à la suite)."""
    res = [l for l in lectures
           if l.get("mode") == "gb" and l.get("score_source") in ("debut-fin", "video-complete") and l.get("damage")
           and isinstance(l.get("score"), (int, float)) and l["score"] >= RC_RUN_MIN and isinstance(l.get("t"), (int, float))
           and (l.get("detail") or {}).get("ecran") != "combat"
           and (l.get("confidence") == "sur" or ((l.get("detail") or {}).get("n_images") or 0) >= 2)]
    runs = []
    for l in sorted(res, key=lambda l: (l.get("confidence") != "sur", -((l.get("detail") or {}).get("n_images") or 0))):
        sur = l.get("confidence") == "sur"
        if not any(l["score"] == rc or l["damage"] == d or (abs(l["t"] - t) <= 60 and not (sur and s)) for t, rc, d, s in runs):
            runs.append((l["t"], l["score"], l["damage"], sur))
    return sorted(r[:3] for r in runs)


def element_du_chapitre(chapitres, t, rc, config):
    """Élément d'une run d'après les chapitres de la description : libellé qui porte son RC, sinon chapitre qui contient l'instant de son
    écran Results. None si aucun élément unique."""
    chapitres = chapitres or []
    els = {e for _, lib in chapitres if rc in rc_annonces(lib) for e in elements.elements_du_titre(lib, config)}
    if len(els) == 1:
        return next(iter(els))
    if els or not isinstance(t, (int, float)):
        return None
    avant = [(b, lib) for b, lib in chapitres if b <= t]
    if not avant:
        return None
    els = elements.elements_du_titre(avant[-1][1], config)
    return els[0] if len(els) == 1 else None


def annonces(video, lectures, config):
    """Signaux qui disent « 2 runs » pour une vidéo : [(signal, preuve)]."""
    titre, chapitres = (video or {}).get("title", ""), (video or {}).get("chapitres") or []
    # 24/12 (vidéo à plusieurs modes) : l'élément d'un segment POC ou BoI n'annonce pas une 2e run GB
    titre = " / ".join(x for x in re.split(r"\s+[/|]\s+", titre) if not re.search(r"(?<![a-z0-9])(?:poc|boi|bot)(?![a-z0-9])", x, re.I))
    chapitres = [c for c in chapitres if re.search(r"(?<![a-z0-9])gb(?![a-z0-9])|guild boss|길드", c[1], re.I)] or chapitres
    mini = ((config or {}).get("gb") or {}).get("rc_total_min", RC_TOTAL_MIN)
    sortie = []
    ecr = ecrans_distincts(lectures)
    if len(ecr) >= 2:
        sortie.append(("ecrans", " + ".join(f"RC {rc} à {t:g} s" for t, rc, _ in ecr)))
    total = max((v for v in rc_annonces(titre) if v >= mini), default=None)
    if total:
        sortie.append(("total_rc", f"titre : {total} RC"))
    if somme_de_degats(titre):
        sortie.append(("somme", "titre : dégâts total = run 1 + run 2"))
    els = {e for _, lib in chapitres for e in elements.elements_du_titre(lib, config)}
    par_run = {v for _, lib in chapitres for v in rc_annonces(lib) if RC_RUN_MIN <= v < mini}
    if len(els) >= 2:
        sortie.append(("chapitres", "chapitres : " + " / ".join(elements.FR[e] for e in sorted(els))))
    elif len(par_run) >= 2:
        sortie.append(("chapitres", "chapitres : " + " / ".join(f"{v} RC" for v in sorted(par_run))))
    els = elements.elements_du_titre(titre, config)
    if len(els) >= 2:
        sortie.append(("titre", "titre : " + " / ".join(elements.FR[e] for e in els)))
    return sortie


def controler(choix, videos, lectures, config):
    """Contradictions entre les signaux et les runs comptées d'une ligne GB : [texte]. Vide = rien ne contredit."""
    pb = []
    for vid in sorted({r["video_id"] for r in choix}):
        video = (videos or {}).get(vid) or {}
        sig = annonces(video, [l for l in lectures if l.get("video_id") == vid], config)
        if len(choix) < 2 and sig:
            pb.append("2 runs annoncées, 1 seule lue (" + " ; ".join(p for _, p in sig) + ")")
        mini = ((config or {}).get("gb") or {}).get("rc_total_min", RC_TOTAL_MIN)
        total = max((v for v in rc_annonces(video.get("title", "")) if v >= mini), default=None)
        if total and len(choix) == 2 and sum(r["score"] for r in choix) != total:
            pb.append(f"titre annonce {total} RC au total, runs lues {' + '.join(str(r['score']) for r in choix)}")
    return pb
