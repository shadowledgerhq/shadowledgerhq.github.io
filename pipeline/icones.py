"""Banque d'icônes et reconnaissance par recherche de gabarit (SPEC_ETAPE2 §0, §2.1). Gratuit : OpenCV
(`py -3 -m pip install opencv-python-headless`) + numpy + Pillow.

Chaque icône de référence (`data/icons/<categorie>/<id>.png`, 128×128, fond transparent) est rognée à son contenu, mise à
plusieurs échelles (fractions de la zone, donc indépendantes de la résolution) et cherchée dans la zone recadrée de l'image
(`cv2.matchTemplate`, `TM_CCOEFF_NORMED`, masque = transparence de l'icône). Le meilleur score par icône sert au classement.
Rien n'est deviné : sous le seuil ou sans écart suffisant avec le 2e candidat, `id` vaut None (-> `unmatched`).
Réglage sur une capture BOT japonaise (14/11/2026) : vrais noyaux 0,60-0,66 contre 0,39-0,57 pour le 2e ; emplacements vides
0,37-0,43. Seuils [À CONFIRMER] dans `pipeline/config/etape2.json`."""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
CATEGORIES = ("hunters", "weapons", "artifact_pieces", "cores", "shadows", "sjw_skills", "blessings", "successors",
              "subjugation_support")
ECHELLES = (0.5, 0.6, 0.7, 0.8)


def _cv():
    try:
        import cv2
        import numpy as np
    except ImportError:
        raise SystemExit("OpenCV absent : py -3 -m pip install opencv-python-headless")
    return cv2, np


def _bgra(img):
    """PIL -> tableau BGRA rogné à la zone opaque (seuil alpha 40)."""
    cv2, np = _cv()
    a = np.asarray(img.convert("RGBA"))
    bgra = np.dstack([a[..., 2], a[..., 1], a[..., 0], a[..., 3]])
    ys, xs = np.where(bgra[..., 3] > 40)
    if len(ys) == 0:
        return None
    return np.ascontiguousarray(bgra[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def _bgr(img):
    cv2, np = _cv()
    a = np.asarray(img.convert("RGB"))
    return np.ascontiguousarray(a[..., ::-1])


class Banque:
    """Icônes de référence d'une catégorie, chargées à la demande."""

    def __init__(self, racine=RACINE, taille=None):
        self.dossier = Path(racine) / "data" / "icons"
        self._cache = {}

    def categorie(self, nom):
        if nom not in self._cache:
            from PIL import Image
            ref = {}
            d = self.dossier / nom
            for f in sorted(d.glob("*.png")) if d.exists() else []:
                try:
                    with Image.open(f) as im:
                        b = _bgra(im)
                except OSError:
                    continue
                if b is not None:
                    ref[f.stem] = b
            self._cache[nom] = ref
        return self._cache[nom]

    def elements(self, nom, zone=(0, 0, 0.3, 0.3), teintes=None):
        """{id: élément lu sur la pastille de l'icône} (v13), mis en cache."""
        cle = ("_elements", nom)
        if cle not in self._cache:
            self._cache[cle] = {k: element_pastille(g, zone, teintes) for k, g in self.categorie(nom).items()}
        return self._cache[cle]

    def ajouter(self, nom, identifiant, image):
        """Pour les tests : ajoute une référence en mémoire."""
        self.categorie(nom)[identifiant] = _bgra(image)
        self._cache.pop(("_elements", nom), None)


def _score(zone, ref, echelles, masques=None):
    cv2, np = _cv()
    cote = min(zone.shape[:2])
    h, w = ref.shape[:2]
    meilleur = -1.0
    for e in echelles:
        s = e * cote / max(h, w)
        r = cv2.resize(ref, (max(8, round(w * s)), max(8, round(h * s))), interpolation=cv2.INTER_AREA)
        if r.shape[0] > zone.shape[0] or r.shape[1] > zone.shape[1]:
            continue
        masque = (r[..., 3] > 128).astype(np.uint8) * 255
        for x0, y0, x1, y1 in masques or ():      # surimpressions du jeu (cadre, +20, Lv., cadenas) : ignorées
            masque[int(y0 * r.shape[0]):int(round(y1 * r.shape[0])), int(x0 * r.shape[1]):int(round(x1 * r.shape[1]))] = 0
        if masque.sum() == 0:
            continue
        out = np.nan_to_num(cv2.matchTemplate(zone, np.ascontiguousarray(r[..., :3]), cv2.TM_CCOEFF_NORMED, mask=masque),
                            nan=-1.0, posinf=-1.0, neginf=-1.0)
        meilleur = max(meilleur, float(out.max()))
    return meilleur


TEINTES_ELEMENT = {"fire": [[330, 360], [0, 15]], "neutral": [[15, 40]], "light": [[40, 70]], "wind": [[70, 150]],
                   "water": [[180, 230]], "dark": [[230, 290]]}          # [À CONFIRMER] v13, teinte en degrés ; mesuré sur les 86 icônes de `sjw_skills` (15 à 20° d'écart)


def element_pastille(image, zone=(0, 0, 0.3, 0.3), teintes=None, minimum=0.03):
    """v13 : élément (fire, water, wind, light, dark, neutral) lu sur la pastille en haut à gauche de la tuile (`image` PIL ou BGRA) :
    teinte médiane des pixels saturés et clairs de `zone`. None si la pastille est illisible ou grise (QTE, ultimate)."""
    cv2, np = _cv()
    if hasattr(image, "convert"):
        image = image.convert("RGB")
        bgr = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
    else:
        bgr = np.ascontiguousarray(image[..., :3])
    h, w = bgr.shape[:2]
    x0, y0, x1, y1 = zone
    reg = bgr[int(y0 * h):max(int(y0 * h) + 1, int(y1 * h)), int(x0 * w):max(int(x0 * w) + 1, int(x1 * w))]
    hsv = cv2.cvtColor(reg, cv2.COLOR_BGR2HSV)
    vif = (hsv[..., 1] > 0.45 * 255) & (hsv[..., 2] > 0.45 * 255)
    if int(vif.sum()) < max(4, minimum * vif.size):
        return None
    # v17 : les rayons dorés d'un glyphe (QTE) débordent dans la zone : on garde la composante d'une teinte d'élément la plus proche du coin
    # haut-gauche (la pastille), pas la teinte médiane de tout ce qui est saturé.
    teinte = hsv[..., 0].astype(float) * 2                  # OpenCV : 0-179 -> degrés
    cands = []
    for nom, plages in (teintes or TEINTES_ELEMENT).items():
        m = (vif & np.logical_or.reduce([(teinte >= a) & (teinte <= b) for a, b in plages])).astype(np.uint8)
        if m.sum() < 4:
            continue
        n, _, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
        for i in range(1, n):
            if 4 <= st[i][4] <= 0.6 * vif.size:        # le fond saturé du cadre (grande tache) n'est pas la pastille (losange)
                cands.append((st[i][4], float(cen[i][0] + cen[i][1]), nom))
    if not cands:                                   # tout est une grande tache (tuile unie) : on la prend telle quelle
        for nom, plages in (teintes or TEINTES_ELEMENT).items():
            m = (vif & np.logical_or.reduce([(teinte >= a) & (teinte <= b) for a, b in plages])).astype(np.uint8)
            if m.sum() >= 4:
                cands.append((int(m.sum()), 0.0, nom))
        if not cands:
            return None
    grand = max(a for a, _, _ in cands)
    return min((d, nom) for a, d, nom in cands if a >= 0.25 * grand)[1]


def _glyphe(bgr, masques, seuil_v, sat_max=0.35, teinte_or=(25, 65)):
    """v13 : masque binaire du glyphe, en valeur HSV : pixels clairs (V > `seuil_v` sur 255) ET blancs (saturation < `sat_max`) OU dorés
    (teinte `teinte_or`, en degrés) ; fond saturé (rouge, bleu, violet) exclu. Les `masques` (fractions) sont mis à 0 (ignorés)."""
    cv2, np = _cv()
    hsv = cv2.cvtColor(np.ascontiguousarray(bgr[..., :3]), cv2.COLOR_BGR2HSV)
    h, sat, v = hsv[..., 0].astype(float) * 2, hsv[..., 1] / 255.0, hsv[..., 2]
    g = ((v > seuil_v) & ((sat < sat_max) | ((h >= teinte_or[0]) & (h <= teinte_or[1])))).astype(np.float32)
    for x0, y0, x1, y1 in masques or ():
        g[int(y0 * g.shape[0]):int(round(y1 * g.shape[0])), int(x0 * g.shape[1]):int(round(x1 * g.shape[1]))] = 0
    return g


def _score_glyphe(zone, ref, echelles, masques, seuil_lum):
    """Comparaison sur le glyphe seul (SPEC v12-v13, compétences de SJW) : tuile et icône de la banque sont réduites au masque binaire du
    glyphe (clair et blanc ou doré), puis corrélées ; fond, cadre et gemme n'entrent plus dans la comparaison."""
    cv2, np = _cv()
    gz = _glyphe(zone, masques, seuil_lum)
    cote = min(zone.shape[:2])
    h, w = ref.shape[:2]
    meilleur = -1.0
    for e in echelles:
        s = e * cote / max(h, w)
        r = cv2.resize(ref, (max(8, round(w * s)), max(8, round(h * s))), interpolation=cv2.INTER_AREA)
        if r.shape[0] > zone.shape[0] or r.shape[1] > zone.shape[1]:
            continue
        gr = _glyphe(r, masques, seuil_lum)
        masque = (r[..., 3] > 128).astype(np.uint8) * 255
        for x0, y0, x1, y1 in masques or ():
            masque[int(y0 * r.shape[0]):int(round(y1 * r.shape[0])), int(x0 * r.shape[1]):int(round(x1 * r.shape[1]))] = 0
        if masque.sum() == 0 or gr.std() == 0 or gz.std() == 0:           # aucun glyphe d'un côté : comparaison impossible
            continue
        out = np.nan_to_num(cv2.matchTemplate(gz, gr, cv2.TM_CCOEFF_NORMED, mask=masque), nan=-1.0, posinf=-1.0, neginf=-1.0)
        meilleur = max(meilleur, float(out.max()))
    return meilleur


def reconnaitre(image, categorie, banque, seuil=0.55, ecart=0.05, restreint=None, echelles=ECHELLES, masques=None, glyphe=None):
    """Cherche dans `image` (PIL, déjà recadrée sur la zone) l'icône de `categorie` qui lui ressemble le plus. Retourne
    {"id", "score", "second", "ok", "best_id"} : `id` = candidat retenu seulement si score ≥ seuil et écart ≥ `ecart`
    avec le 2e candidat ; sinon `id` None et `best_id` garde le meilleur (pour `unmatched`). `restreint` = ids permis ;
    `masques` = rectangles (fractions de l'icône) ignorés dans la comparaison ; `glyphe` = seuil de luminosité (0-255) : comparaison
    sur le glyphe blanc seul (v12), les `masques` s'appliquent alors aux deux masques binaires."""
    ref = banque.categorie(categorie)
    if restreint is not None:
        ref = {k: v for k, v in ref.items() if k in restreint}
    if not ref:
        return {"id": None, "score": 0.0, "second": 0.0, "ok": False, "best_id": None, "absente": True}
    zone = _bgr(image)
    if glyphe:
        notes = sorted(((_score_glyphe(zone, g, echelles, masques, glyphe), k) for k, g in ref.items()), reverse=True)
    else:
        notes = sorted(((_score(zone, g, echelles, masques), k) for k, g in ref.items()), reverse=True)
    meilleur, ident = notes[0]
    second = notes[1][0] if len(notes) > 1 else 0.0
    ok = meilleur >= seuil and (meilleur - second) >= ecart
    return {"id": ident if ok else None, "score": round(meilleur, 3), "second": round(second, 3), "ok": ok, "best_id": ident,
            "scores": {k: round(v, 4) for v, k in notes}}       # 06/12 : tous les candidats (vote par colonne des artefacts)


def recadrer(image, zone):
    """`zone` = [x0, y0, x1, y1] en fractions de l'image."""
    w, h = image.size
    x0, y0, x1, y1 = zone
    return image.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
