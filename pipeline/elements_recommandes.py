"""10/12 (objectif 100 % sûr) : lecture des « Recommended Element » (les 2 icônes sous le nom du boss, écran d'accueil Guild Boss, `gb_record`)
par GABARITS DE FORME (flamme, goutte, volutes de vent, croissant), jamais par la couleur seule (Ténèbres violet lu « Eau » = erreur
Ahmad1195 du 05/12). Gabarits : pipeline/config/elements_recommandes/<element>.png (recadrés sur des captures réelles, 1080p).
Preuve d'écran : `lire(image)` -> [éléments] (2 icônes sur la même ligne, scores >= SEUIL) ou None ; jamais deviné.
`semaine_conforme(lus, attendus)` : vrai/faux/None (None = lecture insuffisante)."""
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent / "config" / "elements_recommandes"
SEUIL = 0.80
ECHELLES = (0.6, 0.7, 0.8, 0.9, 1.0, 1.15, 1.3, 1.5)
_GABARITS = {}


def _gabarits():
    import cv2
    if not _GABARITS:
        for f in sorted(DOSSIER.glob("*.png")):
            _GABARITS[f.stem] = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2GRAY)
    return _GABARITS


def lire(chemin):
    """[éléments triés par x] des deux icônes lues, ou None (image illisible, moins de 2 icônes sûres, icônes non alignées)."""
    import cv2
    import numpy as np
    img = cv2.imread(str(chemin))
    if img is None:
        return None
    h, w = img.shape[:2]
    y0, y1, x0, x1 = int(h * 0.80), int(h * 0.99), int(w * 0.33), int(w * 0.72)
    g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    hits = []                                              # (score, élément, x, y)
    for nom, t in _gabarits().items():
        for e in ECHELLES:
            tt = cv2.resize(t, None, fx=e * h / 1080, fy=e * h / 1080, interpolation=cv2.INTER_AREA if e < 1 else cv2.INTER_CUBIC)
            if tt.shape[0] < 10 or tt.shape[0] >= g.shape[0] or tt.shape[1] >= g.shape[1]:
                continue
            r = cv2.matchTemplate(g, tt, cv2.TM_CCOEFF_NORMED)
            ys, xs = np.where(r >= SEUIL)
            hits += [(float(r[y, x]), nom, int(x + tt.shape[1] / 2), int(y + tt.shape[0] / 2)) for y, x in zip(ys, xs)]
    hits.sort(reverse=True)
    gardes = []
    for s, nom, x, y in hits:                              # suppression des doublons voisins (même icône, autre gabarit/échelle)
        if all(abs(x - gx) > 14 or abs(y - gy) > 14 for _, _, gx, gy in gardes):
            gardes.append((s, nom, x, y))
    if len(gardes) != 2 or abs(gardes[0][3] - gardes[1][3]) > 8 or gardes[0][1] == gardes[1][1]:
        return None
    return [nom for _, nom, _, _ in sorted(gardes, key=lambda g: g[2])]


def semaine_conforme(lus, attendus):
    """True si les 2 éléments lus sont ceux de la semaine, False s'ils diffèrent (preuve d'écran), None si lecture insuffisante."""
    if not lus or len(lus) != 2 or not attendus:
        return None
    return set(lus) == set(attendus)


def preuves(dossier, video_id):
    """[(t, éléments lus, nom de fichier)] pour les images archivées `<video_id>_*_gb_record.(jpg|png)` (écran d'accueil Guild Boss) dont
    la lecture des 2 icônes est sûre. Triées par t. Ne lève jamais."""
    import re
    sortie = []
    for f in sorted(Path(dossier).glob(f"{video_id}_*_gb_record.*")):
        if f.suffix.lower() not in (".jpg", ".png"):
            continue
        m = re.search(r"_(\d+(?:\.\d+)?)_gb_record$", f.stem)
        try:
            els = lire(f)
        except Exception:      # noqa: BLE001
            els = None
        if m and els:
            sortie.append((float(m.group(1)), els, f.name))
    return sorted(sortie)


def verdict_video(preuves_video, attendus, images_min=2):
    """(False, lus, preuves) si >= `images_min` images (t distincts) donnent le MÊME couple, différent de `attendus`, et qu'aucune image ne
    donne le couple attendu ; (True, ...) si au moins une image donne le couple attendu ; None sinon (pas assez de preuves : jamais de rejet)."""
    if not attendus or not preuves_video:
        return None, None, preuves_video
    couples = [frozenset(els) for _, els, _ in preuves_video]
    if any(c == frozenset(attendus) for c in couples):
        return True, sorted(attendus), preuves_video
    if len({t for t, _, _ in preuves_video}) >= images_min and len(set(couples)) == 1:
        return False, sorted(couples[0]), preuves_video
    return None, None, preuves_video
