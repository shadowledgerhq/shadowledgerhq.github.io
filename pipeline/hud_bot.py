"""27/12 (vr_GWhoQ3NU, 리히온) : quand la run filmée est MOINS bonne que le record du joueur, l'écran RESULT du BOT affiche le RECORD
(phases, bandeau) et non la run : seul le temps de jeu (33) le trahit. Le temps de la run est alors lu sur le HUD figé de fin (CLEAR) :
chrono en haut à droite, « Phase 3 » sous le chrono et l'écart au record (+05.850).

Barre « sûr » : chrono = temps de la Phase 3 = record affiché au RESULT + écart, AU MILLIÈME, sur >= 2 images. Une seule égalité manquante :
rien. Zones calées sur un écran 16:9 ; autre format : rien."""
import chiffres_gb
import chrono_gabarits

CHRONO = [0.868, 0.034, 0.093, 0.046]
PHASE = [0.858, 0.108, 0.070, 0.034]
ECART = [0.925, 0.108, 0.060, 0.034]
IMAGES_MIN = 2


def _s(t):
    m, s = t.split(":")
    return round(int(m) * 60 + float(s), 3)


def _ecarts(img):
    """Lectures (en secondes) de l'écart « +SS.mmm », une par vue lisible."""
    cv2, _ = chiffres_gb._cv()
    tpl = chiffres_gb.gabarits()
    H, W = img.shape[:2]
    x, y, l, h = ECART
    crop = img[int(y * H):int((y + h) * H), int(x * W):int((x + l) * W)]
    sortie = set()
    if not tpl or crop.size == 0:
        return sortie
    for v in chrono_gabarits._vues(crop):
        for haut in chiffres_gb._hauteurs(v):
            f = chiffres_gb.HN / haut
            chaine, _, _ = chiffres_gb._chaine(cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC), tpl)
            s = "".join(c[2] for c in chaine)
            if len(s) >= 5 and s.isdigit():
                sortie.add(int(s[-5:]) / 1000)
    return sortie


def lire(img):
    """{"chronos", "phases", "ecarts"} : ensembles de temps en secondes lus sur l'image, ou None."""
    H, W = img.shape[:2]
    if abs(W / H - 16 / 9) > 0.02:
        return None
    chronos = {_s(t) for t in chrono_gabarits.lire_zone(img, CHRONO)}
    if not chronos:
        return None
    return {"chronos": chronos, "phases": {_s(t) for t in chrono_gabarits.lire_zone(img, PHASE)}, "ecarts": _ecarts(img)}


def temps_de_la_run(lectures_hud, record):
    """Temps de la run prouvé par la somme « record + écart », avec le nombre d'images, sinon (None, []).
    `lectures_hud` : [(t, lire(img))] ; `record` : temps de la Phase 3 affiché au RESULT."""
    preuves = {}
    for t, l in lectures_hud:
        for c in (l["chronos"] & l["phases"]) if l else ():
            if any(round(record + e, 3) == c for e in l["ecarts"] if e > 0):
                preuves.setdefault(c, []).append(t)
    if len(preuves) != 1:
        return None, []
    (c, ts), = preuves.items()
    return (c, ts) if len(set(ts)) >= IMAGES_MIN else (None, [])


def record_affiche(l):
    """Record montré par une lecture RESULT dont le temps de jeu dépasse la Phase 3 (la run filmée n'est pas le temps affiché), sinon None."""
    d = l.get("detail") or {}
    ph, pt = d.get("phases") or [], d.get("play_time")
    if l.get("mode") != "bot" or len(ph) != 3 or not isinstance(pt, (int, float)) or l.get("t") is None:
        return None
    return ph[-1] if pt - int(ph[-1]) > 1 else None


def lecture_de_la_run(resultat, temps, ts):
    d = resultat.get("detail") or {}
    return dict(resultat, t=int(min(ts)), score=temps, exact=True, confidence="sur",
                detail={"hud_chrono": True, "record_affiche": d["phases"][-1], "play_time": d.get("play_time"), "par_t": sorted(set(ts)),
                        "armes_sjw_vides": d.get("armes_sjw_vides")},
                notes=[n for n in resultat.get("notes", []) if not n.startswith("contrôle BOT")]
                + [f"run lue sur le HUD de fin ({len(set(ts))} images) = record affiché {d['phases'][-1]:.3f} + écart"])


def instants(l):
    """Premier instant de chaque écran RESULT distinct de la lecture (`par_t` à plus de 10 s d'écart) : un écran par tentative filmée."""
    ts, sortie, avant = sorted(set((l.get("detail") or {}).get("par_t") or []) | {l["t"]}), [], None
    for t in ts:
        if avant is None or t - avant > 10:
            sortie.append(int(t))
        avant = t
    return sortie
