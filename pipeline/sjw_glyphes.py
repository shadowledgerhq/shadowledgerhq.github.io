"""Compétences de SJW (SPEC_ETAPE2 v17) : reconnaissance « famille de glyphe + élément de la pastille ».

1. Familles : icônes de la banque au même dessin = même `parent_skill` de la base (variantes d'une compétence ou d'une rune d'ultime,
   qui ne diffèrent que par l'élément) ; sans `parent_skill`, l'icône est sa propre famille. Contrôle banque contre banque : `diag_sjw_skills.py`.
2. Famille de la tuile : glyphe blanc/doré recadré à sa boîte, composantes minuscules ou excentrées retirées (éclats du fond), comparé à chaque
   icône de la banque par trois mesures (corrélation sur boîte normalisée, recouvrement à aire normalisée, points SIFT concordants) ;
   les scores des familles candidates sont normalisés (z) et additionnés.
3. Variante : l'élément de la pastille (v13) choisit l'icône de la famille ; pastille grise -> variante `None`, famille notée dans `note`.
Rien de sûr -> `id` None (jamais deviné)."""
import itertools
from icones import _cv, _glyphe, element_pastille, _bgr

N = 32          # côté de la comparaison par corrélation
R = 64          # côté de la comparaison à aire normalisée
SZ = 200        # côté des images SIFT
TS = 120        # côté auquel la tuile est ramenée
_cache = {}


def famille(ident, db):
    """Famille de glyphe d'une icône : `parent_skill` de la base, sinon l'icône elle-même."""
    return (db.get(ident) or {}).get("parent_skill") or ident


def _composantes(g, frac):
    cv2, np = _cv()
    n, lab, st, _ = cv2.connectedComponentsWithStats(g, connectivity=8)
    keep = np.zeros_like(g)
    H, W = g.shape
    for i in range(1, n):
        if st[i][4] >= frac * H * W:
            keep[lab == i] = 1
    return keep


def _boite(g):
    _, np = _cv()
    ys, xs = np.where(g > 0)
    if len(ys) < 12:
        return None
    return g[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _prep_corr(g, tuile):
    """Glyphe recadré à sa boîte, mis à N x N (flou léger). Tuile : composantes excentrées (centre hors de 10-90 %) retirées."""
    cv2, np = _cv()
    g = (g > 0).astype(np.uint8)
    if tuile:
        n, lab, st, cen = cv2.connectedComponentsWithStats(g, connectivity=8)
        keep = np.zeros_like(g)
        H, W = g.shape
        for i in range(1, n):
            if st[i][4] >= 0.012 * H * W and 0.1 * W < cen[i][0] < 0.9 * W:
                keep[lab == i] = 1
        g = keep
    c = _boite(g)
    if c is None:
        return None
    c = c.astype(np.float32)
    h, w = c.shape
    s = N / max(h, w)
    c = cv2.resize(c, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)
    o = np.zeros((N, N), np.float32)
    y, x = (N - c.shape[0]) // 2, (N - c.shape[1]) // 2
    o[y:y + c.shape[0], x:x + c.shape[1]] = c
    return cv2.GaussianBlur(o, (0, 0), 1.5)


def _corr(a, b):
    _, np = _cv()
    a, b = a - a.mean(), b - b.mean()
    d = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / d) if d else -1.0


def _prep_aire(m, cible=8.0):
    """Masque centré sur son centroïde, échelle = racine de l'aire (insensible aux traînées qui élargissent la boîte)."""
    cv2, np = _cv()
    ys, xs = np.where(m > 0)
    if len(ys) < 12:
        return None
    cy, cx = ys.mean(), xs.mean()
    f = cible / np.sqrt(len(ys))
    M = np.float32([[f, 0, R / 2 - f * cx], [0, f, R / 2 - f * cy]])
    return cv2.GaussianBlur(cv2.warpAffine(m.astype(np.float32), M, (R, R), flags=cv2.INTER_AREA), (0, 0), 1.2)


def _sim_aire(a, b, decal=5):
    _, np = _cv()
    if a is None or b is None:
        return -1.0
    meilleur = -1.0
    for dy, dx in itertools.product(range(-decal, decal + 1, 2), repeat=2):
        bb = np.roll(np.roll(b, dy, 0), dx, 1)
        n = float(np.sqrt((a * a).sum() * (bb * bb).sum()))
        if n > 0:
            meilleur = max(meilleur, float((a * bb).sum() / n))
    return meilleur


def _img_sift(m):
    cv2, np = _cv()
    if m is None:
        return None
    h, w = m.shape
    f = SZ * 0.8 / max(h, w)
    r = cv2.resize(m.astype(np.float32), (max(4, round(w * f)), max(4, round(h * f))), interpolation=cv2.INTER_AREA)
    o = np.zeros((SZ, SZ), np.float32)
    y, x = (SZ - r.shape[0]) // 2, (SZ - r.shape[1]) // 2
    o[y:y + r.shape[0], x:x + r.shape[1]] = r
    return (cv2.GaussianBlur(o, (0, 0), 2.0) * 255).astype(np.uint8)


def _sift():
    cv2, _ = _cv()
    if "sift" not in _cache:
        _cache["sift"] = cv2.SIFT_create(nfeatures=200, contrastThreshold=0.02)
    return _cache["sift"]


def _inliers(kt, dt, kb, db_):
    cv2, np = _cv()
    if dt is None or db_ is None or len(kt) < 3 or len(kb) < 3:
        return 0
    paires = [x for x in cv2.BFMatcher().knnMatch(dt, db_, k=2) if len(x) == 2]
    bons = [a for a, b in paires if a.distance < 0.8 * b.distance]
    if len(bons) < 3:
        return 0
    src = np.float32([kt[a.queryIdx].pt for a in bons])
    dst = np.float32([kb[a.trainIdx].pt for a in bons])
    _, inl = cv2.estimateAffinePartial2D(src, dst, ransacReprojThreshold=12)
    return int(inl.sum()) if inl is not None else 0


def _traits_banque(banque, cat, ident, masques, seuil):
    """Descripteurs d'une icône de la banque (calculés une fois par banque)."""
    cle = (id(banque), cat, ident)
    if cle not in _cache:
        _, np = _cv()
        g = _glyphe(banque.categorie(cat)[ident], masques, seuil)
        gc = _composantes((g > 0).astype(np.uint8), 0.004)
        b = _boite(gc)
        kp, ds = (_sift().detectAndCompute(_img_sift(b), None) if b is not None else ([], None))
        _cache[cle] = {"corr": _prep_corr(g, False), "aire": _prep_aire(gc), "sift": (kp, ds)}
    return _cache[cle]


def traits_tuile(rec, masques, seuil):
    cv2, np = _cv()
    bgr = cv2.resize(_bgr(rec), (TS, TS), interpolation=cv2.INTER_AREA)
    g = _glyphe(bgr, masques, seuil)
    gc = _composantes((g > 0).astype(np.uint8), 0.01)
    kp, ds = (_sift().detectAndCompute(_img_sift(gc), None) if gc.any() else ([], None))
    return {"corr": _prep_corr(_glyphe(_bgr(rec), masques, seuil), True), "aire": _prep_aire(gc), "sift": (kp, ds)}


def scores_icone(tuile, trait):
    """Les trois mesures d'une tuile contre une icône : (corrélation, recouvrement à aire normalisée, points SIFT concordants)."""
    a = _corr(tuile["corr"], trait["corr"]) if tuile["corr"] is not None and trait["corr"] is not None else -1.0
    b = _sim_aire(tuile["aire"], trait["aire"])
    c = _inliers(tuile["sift"][0], tuile["sift"][1], trait["sift"][0], trait["sift"][1])
    return a, b, c


def _z(valeurs):
    _, np = _cv()
    v = np.array(valeurs, float)
    return (v - v.mean()) / (v.std() + 1e-9)


def reserve(slot, db):
    """Icônes de la base candidates pour un emplacement : QTE, ultimes (rune d'ultime ou ultime lui-même) ou compétences normales."""
    qte = {k for k, x in db.items() if x.get("type") == "qte"}
    ult = {k for k, x in db.items() if x.get("type") == "ultimate" or x.get("parent_skill") == "commanders-touch-ultimate"}
    if slot.startswith("qte"):
        return qte
    if slot == "ultimate":
        return ult
    return set(db) - qte - ult


def reconnaitre_sjw(rec, slot, banque, db, cfg):
    """`rec` = tuile PIL recadrée ; `slot` = skill_1, skill_2, ultimate, qte_1…qte_3 ; `db` = {id: entrée} de `sjw_skills`.
    Retourne {"id", "famille", "element", "score", "marge", "ok", "best_id", "note"} ; `id` None si rien de sûr."""
    p = cfg.get("sjw_skills_v17") or {}
    masques, seuil = (cfg.get("masques") or {}).get("sjw_skills"), (cfg.get("glyphe") or {}).get("sjw_skills", 200)
    zone = tuple(((cfg.get("pastille") or {}).get("sjw_skills") or {}).get("zone", (0, 0, 0.3, 0.3)))
    teintes = ((cfg.get("pastille") or {}).get("sjw_skills") or {}).get("teintes")
    elems = banque.elements("sjw_skills", zone, teintes)
    present = {k for k in banque.categorie("sjw_skills")}
    pool = {k for k in reserve(slot, db) if k in present}
    sortie = {"id": None, "famille": None, "element": None, "score": 0.0, "marge": 0.0, "ok": False, "best_id": None, "note": None}
    if not pool:
        return sortie
    e = element_pastille(rec, zone, teintes)
    sortie["element"] = e
    familles = {}
    for k in sorted(pool):
        familles.setdefault(famille(k, db), []).append(k)
    # une famille est candidate si une de ses icônes porte l'élément lu (pastille grise : icône sans élément)
    cand = {f: ms for f, ms in familles.items() if any(elems.get(m) == e for m in ms)} or (
        {f: ms for f, ms in familles.items()} if e is None else {})
    if not cand:
        return sortie
    t = traits_tuile(rec, masques, seuil)
    if t["corr"] is None and t["aire"] is None:
        sortie["note"] = "glyphe illisible"
        return sortie
    brut = {}
    for f, ms in cand.items():
        s = [scores_icone(t, _traits_banque(banque, "sjw_skills", m, masques, seuil)) for m in ms]
        brut[f] = tuple(max(x[i] for x in s) for i in range(3))
    noms = sorted(brut)
    comb = {f: brut[f][0] for f in noms}
    if len(noms) >= 3:
        zs = [_z([brut[f][i] for f in noms]) for i in range(3)]
        comb = {f: float(sum(z[j] for z in zs)) for j, f in enumerate(noms)}
    classes = sorted(((v, f) for f, v in comb.items()), reverse=True)
    top, f1 = classes[0]
    second = classes[1][0] if len(classes) > 1 else None
    a, b, c = brut[f1]
    sortie.update({"famille": f1, "score": round(top, 3)})
    marge = (top - second) if second is not None else None
    sortie["marge"] = round(marge, 3) if marge is not None else None
    # garde-fou : plusieurs familles -> marge exigée ; une seule (élément unique) -> le glyphe doit ressembler un minimum
    if len(noms) >= 3:
        sur = marge >= p.get("marge", 1.5) and top >= p.get("z_min", 3.0)
    elif len(noms) == 2:
        sur = marge >= p.get("marge2", 0.1) and (a >= p.get("corr_min", 0.54) or c >= p.get("sift_min", 15))
    elif e is None:         # une seule famille sans élément (ex. QTE foulee-de-lombre) : ne pas la prendre pour une pastille illisible
        sur = a >= p.get("corr_min", 0.54) or c >= p.get("sift_min", 15)
    else:
        sur = a >= p.get("corr_min_unique", 0.15) or c >= p.get("sift_min", 15)
    membres = [m for m in cand[f1] if elems.get(m) == e]
    ident = None
    if sur and len(membres) == 1:
        ident = membres[0]
    elif sur and len(membres) > 1:
        sortie["note"] = f"famille {f1}: plusieurs icônes de même élément"
    elif not sur:
        sortie["note"] = None
    sortie["best_id"] = membres[0] if membres else None
    if sur and e is None and ident is None:
        sortie["note"] = f"famille {f1} sans élément"
    sortie["ok"] = ident is not None
    if ident is not None and a < p.get("faible_corr", 0.30) and c < p.get("faible_sift", 30):       # v18 : id gardé, dessin faible
        sortie["note"] = "lue surtout par l'élément"
    sortie["id"] = ident
    return sortie
