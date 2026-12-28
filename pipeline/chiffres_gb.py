"""06/12 : lecteur de chiffres de l'écran Results GB par GABARITS de la police du jeu (en plus de tesseract).

Pourquoi : tesseract confond les chiffres étroits de la police du jeu (5/9, 6/8, 3/9, 1 de tête perdu) ; une seule erreur suffit à
fausser la somme Player's Score + Successor + 6 Hunter Rank = Final Score (Ahmad1195, Eden, Zefir, semaine 2026-12-03).

Méthode (fonctions pures, OpenCV + numpy ; sans eux : rien, jamais d'exception) :
1. zone recadrée (mêmes fractions que tesseract, `config.gb.zones` / `zones_successeur`, recalées sur bandes noires), canal max(R, G, B)
   (chiffres blancs ou dorés), binarisée (Otsu) ; hauteur des chiffres = hauteur de composante la plus fréquente (2 essais) ;
   image ramenée à des chiffres de `HN` pixels de haut ;
2. chaque gabarit (0-9, `pipeline/config/chiffres_gb/<c>.png`, appris par `apprendre` sur des écrans dont la somme tombe juste)
   est cherché le long de la ligne (corrélation normalisée >= `SEUIL`, sur une composante haute) ; chevauchements : le meilleur ;
3. format du jeu vérifié depuis la droite : une virgule tous les 3 chiffres (écart entre l'encre de deux chiffres ou encre sous la
   ligne). Arrêt à la première entorse : chiffres de tête perdus -> nombre plus court. Plusieurs lectures possibles -> toutes rendues.

Ces lectures ne sont JAMAIS retenues seules : ce sont des CANDIDATS. `ecrans.resoudre_par_somme` ne garde un Final Score que si une
combinaison de valeurs réellement lues (tesseract ou gabarits) donne la somme exacte au chiffre près, et que toutes les combinaisons
exactes donnent le même Final Score (sinon rien, jamais deviné).

    python3 pipeline/chiffres_gb.py apprendre      # reconstruit les gabarits depuis pipeline/config/chiffres_gb/exemples.json
    python3 pipeline/chiffres_gb.py lire <image> [--successeur]
"""
import json
import sys
from pathlib import Path

HN = 40                 # hauteur normalisée des chiffres (pixels)
SEUIL = 0.75            # corrélation minimale d'un chiffre
SEUIL_TETE = 0.55       # 1er chiffre sur le portrait : candidat seulement (voir _tete)
DEBORD = 0.25            # part de la largeur d'une zone de rang ajoutée à gauche
DOSSIER = Path(__file__).resolve().parent / "config" / "chiffres_gb"
CHAMPS = {"joueur": "player_score", "successeur": "successor_score", "final": "final_score",
          **{f"rang_{k}": f"hunter_rank_{k}" for k in range(1, 7)}}
_cache = {}

PORTRAIT_SUCCESSEUR = 0.3      # part gauche de la zone Successor occupée par le portrait

def _cv():
    try:
        import cv2
        import numpy as np
        return cv2, np
    except Exception:
        return None, None


def gabarits(dossier=DOSSIER):
    """{chiffre: image en niveaux de gris de hauteur HN} ; {} si absents."""
    cle = str(dossier)
    if cle not in _cache:
        cv2, _ = _cv()
        g = {}
        if cv2 is not None:
            for c in "0123456789":
                f = Path(dossier) / f"{c}.png"
                if f.exists():
                    im = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)
                    if im is not None:
                        g[c] = im
        _cache[cle] = g
    return _cache[cle]


def _hauteurs(v):
    """Hauteurs de chiffres probables (les 2 plus fréquentes, à 1 pixel près) dans la zone."""
    cv2, np = _cv()
    _, m = cv2.threshold(v, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    hs = [int(st[i][3]) for i in range(1, n) if st[i][4] > 15 and 0.25 * m.shape[0] < st[i][3] < 0.8 * m.shape[0]]
    if not hs:
        return []
    poids = {h: sum(1 for x in hs if abs(x - h) <= 1) for h in set(hs)}
    choix = []
    for h in sorted(poids, key=lambda h: (-poids[h], -h)):
        if poids[h] >= 3 and all(abs(h - c) > 2 for c in choix):
            choix.append(h)
        if len(choix) == 2:
            break
    return choix


def _composantes(big):
    cv2, _ = _cv()
    _, m = cv2.threshold(big, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    return m, [tuple(int(a) for a in st[i]) for i in range(1, n)]


def _chaine(big, tpl):
    """Chiffres reconnus de gauche à droite, dans la ligne de texte la plus à droite : [(score, x, chiffre, largeur)], top, masque."""
    cv2, np = _cv()
    m, cs = _composantes(big)
    hautes = [c for c in cs if abs(c[3] - HN) <= 4]
    if not hautes:
        return [], 0, m
    top = int(np.median([c[1] for c in hautes]))
    bande = big[max(0, top - 3):min(big.shape[0], top + HN + 3)]
    grandes = [c for c in cs if c[3] >= HN - 4 and c[1] <= top + 4 and c[1] + c[3] >= top + HN - 4]
    cands = []
    for ch, t in tpl.items():
        if bande.shape[0] < t.shape[0] or bande.shape[1] < t.shape[1]:
            continue
        r = cv2.matchTemplate(bande, t, cv2.TM_CCOEFF_NORMED).max(axis=0)
        w = t.shape[1]
        for x in range(len(r)):
            if r[x] >= SEUIL and (x == 0 or r[x] >= r[x - 1]) and (x == len(r) - 1 or r[x] >= r[x + 1]) \
                    and any(min(x + w, g[0] + g[2]) - max(x, g[0]) >= 0.6 * w for g in grandes):
                cands.append((float(r[x]), x, ch, w))
    cands.sort(reverse=True)
    acc = []
    for s, x, ch, w in cands:
        if all(min(x + w, a[1] + a[3]) - max(x, a[1]) < 0.35 * min(w, a[3]) for a in acc):
            acc.append((s, x, ch, w))
    acc.sort(key=lambda a: a[1])
    net = []
    for a in acc:
        if net and a[1] - (net[-1][1] + net[-1][3]) < 0:
            if a[0] > net[-1][0]:
                net[-1] = a
            continue
        net.append(a)
    if not net:
        return [], top, m
    chaine = [net[-1]]
    for a in reversed(net[:-1]):
        if chaine[0][1] - (a[1] + a[3]) > 0.9 * HN:
            break
        chaine.insert(0, a)
    return chaine, top, m


def _tete(big, chaine, top, tpl):
    """21/12 : 1er chiffre posé sur le portrait (cheveux clairs), sous SEUIL : meilleur chiffre juste à gauche de la chaîne, corrélation >=
    SEUIL_TETE. Simple candidat de plus : seule la somme exacte des 8 lignes peut le retenir (5AIEdmBHDeQ rang 4 : « 1, » sur une mèche)."""
    cv2, _ = _cv()
    bande, x0 = big[max(0, top - 3):min(big.shape[0], top + HN + 3)], chaine[0][1]
    mieux = None
    for ch, t in tpl.items():
        w = t.shape[1]
        if bande.shape[0] < t.shape[0] or bande.shape[1] < w or x0 - w < 0:
            continue
        r = cv2.matchTemplate(bande, t, cv2.TM_CCOEFF_NORMED).max(axis=0)
        for x in range(max(0, x0 - w - int(0.5 * HN)), min(x0 - w + 2, len(r))):
            if r[x] >= SEUIL_TETE and (mieux is None or r[x] > mieux[0]):
                mieux = (float(r[x]), x, ch, w)
    return mieux


def _lectures(chaine, top, m):
    """Textes compatibles avec le format (virgule tous les 3 chiffres depuis la droite) selon plusieurs règles de virgule."""
    _, np = _cv()
    if len(chaine) == 1 and chaine[0][2] == "0":
        return {"0"}
    bande = m[top:top + HN]

    def bornes(a):
        cols = np.where((bande[:, a[1]:a[1] + a[3]] > 0).sum(axis=0) >= 2)[0]
        return (a[1] + int(cols[0]), a[1] + int(cols[-1])) if len(cols) else (a[1], a[1] + a[3])

    def encre_dessous(b1, b2):
        zone = m[top + HN + 1:top + HN + int(0.35 * HN), max(0, b1[1] - 2):b2[0] + 2]
        return bool(zone.size) and int((zone > 0).sum()) >= 0.02 * HN * HN

    def lire(ch):
        bs = [bornes(a) for a in ch]
        ecarts = [b[0] - a[1] for a, b in zip(bs, bs[1:])]
        encres = [encre_dessous(a, b) for a, b in zip(bs, bs[1:])]
        regles = [lambda g, k, t=t: g >= t * HN for t in (0.2, 0.25, 0.3)] + [lambda g, k: g >= 0.27 * HN or (g > 0.18 * HN and k)]
        tries = sorted(ecarts)
        if len(tries) >= 4:
            petit, grand = float(np.median(tries[:max(1, len(tries) * 2 // 3)])), tries[-1]
            if grand - petit >= 0.15 * HN:
                regles.append(lambda g, k, s=(petit + grand) / 2: g >= s)
        sortie = set()
        for regle in regles:
            virg = [regle(g, k) for g, k in zip(ecarts, encres)]
            n = 1
            for j in range(len(virg) - 1, -1, -1):
                if virg[j] != (n % 3 == 0):
                    break
                n += 1
            if n >= 4:
                sortie.add("".join(a[2] for a in ch[-n:]))
        return sortie, ecarts
    sortie, ecarts = lire(chaine)
    if ecarts and ecarts[-1] <= 1 and len(chaine) >= 5:      # bord de la case lu comme un « 1 » collé au dernier chiffre
        sortie |= lire(chaine[:-1])[0]
    return sortie


def lire_nombre(crop_bgr, tpl=None, une_vue=False):
    """Zone BGR (numpy) -> [valeurs candidates] (triées), [] si rien de lisible."""
    cv2, np = _cv()
    tpl = gabarits() if tpl is None else tpl
    if cv2 is None or not tpl or crop_bgr is None or getattr(crop_bgr, "size", 0) == 0:
        return []
    try:
        # 21/12 : 2e vue, canal min(B, G, R) : les chiffres blancs y restent clairs, le portrait coloré du chasseur (rangs 4 à 6, 1er chiffre
        # posé dessus) s'efface. Candidats réunis : seule la somme exacte tranche.
        vues = (crop_bgr.max(axis=2), crop_bgr.min(axis=2)) if crop_bgr.ndim == 3 else (crop_bgr,)
        if crop_bgr.ndim == 3 and not une_vue:      # 3e vue : relief local (top-hat) : 1er chiffre collé à des cheveux clairs (09em9YQ1wzg)
            n = int(crop_bgr.shape[0] * 0.45) | 1
            vues += (cv2.morphologyEx(vues[1], cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (n, n))),)
        sortie = set()
        for v in vues[:1] if une_vue else vues:
            for h in _hauteurs(v):
                f = HN / h
                big = cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
                chaine, top, m = _chaine(big, tpl)
                if chaine:
                    sortie |= {int(t) for t in _lectures(chaine, top, m)}
                    tete = None if une_vue else _tete(big, chaine, top, tpl)
                    if tete:
                        sortie |= {int(t) for t in _lectures([tete] + chaine, top, m)}
        return sorted(sortie)
    except Exception:
        return []


def _hauteurs_compteur(v):
    """Hauteurs de chiffres d'un compteur court (1 à 3 chiffres : `_hauteurs` en exige 3 de même taille)."""
    cv2, _ = _cv()
    _, m = cv2.threshold(v, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    hs = [int(st[i][3]) for i in range(1, n) if st[i][4] > 15 and 0.25 * m.shape[0] < st[i][3] < 0.65 * m.shape[0]]
    if not hs:
        return []
    poids = {h: sum(1 for x in hs if abs(x - h) <= 1) for h in set(hs)}
    return [h for h in sorted(poids, key=lambda h: (-poids[h], -h))[:1] if poids[h] >= 1]


def _compteur_vue(v, tpl):
    """Valeur d'un compteur court dans une vue où SEULS les chiffres sont clairs : chaque composante haute doit être un chiffre reconnu
    (sinon None : jamais un « 7 » pour « 177 »)."""
    cv2, _ = _cv()
    for h in _hauteurs_compteur(v):
        big = cv2.resize(v, None, fx=HN / h, fy=HN / h, interpolation=cv2.INTER_CUBIC)
        chaine, top, _ = _chaine(big, tpl)
        _, cs = _composantes(big)
        hautes = [c for c in cs if c[3] >= HN - 4 and c[1] <= top + 4 and c[4] > 100]
        if not chaine or len(chaine) > 3 or len(hautes) != len(chaine):
            continue
        if any(b[1] - (a[1] + a[3]) > 0.35 * HN for a, b in zip(chaine, chaine[1:])):
            continue
        return int("".join(a[2] for a in chaine))
    return None


def lire_compteur(crop_bgr, tpl=None):
    """09/12 : compteur court du Results (`Rage Count`, 1 à 3 chiffres, chiffres turquoise, sans virgule) -> [valeurs candidates].
    Deux vues (canal max, canal min(G, B) : la case claire fond le chiffre dans la 1re) ; chiffres jointifs de la police du jeu.
    Un seul candidat accepté (désaccord entre vues : []). Jamais retenu seul par la fusion : voir `ocr_ecrans._appliquer_zones`."""
    cv2, np = _cv()
    tpl = gabarits() if tpl is None else tpl
    if cv2 is None or not tpl or crop_bgr is None or getattr(crop_bgr, "size", 0) == 0 or crop_bgr.ndim != 3:
        return []
    try:
        # 21/12 : vue « turquoise » (min(G, B) - R) d'abord : le fond clair de la case y disparaît (203, 206, 204 bien nets rendus vides
        # par les deux autres vues) ; elle suffit si elle lit une valeur, sinon les deux vues d'avant.
        c16 = crop_bgr.astype(np.int16)
        turquoise = np.clip(2 * (np.minimum(c16[:, :, 0], c16[:, :, 1]) - c16[:, :, 2]), 0, 255).astype(np.uint8)
        lu = _compteur_vue(turquoise, tpl)
        if lu is not None:
            return [lu]
        vues = (crop_bgr.max(axis=2), np.minimum(crop_bgr[:, :, 1], crop_bgr[:, :, 2]))
        trouves = set()
        for v in vues:
            for h in _hauteurs_compteur(v):
                f = HN / h
                big = cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
                chaine, _, _ = _chaine(big, tpl)
                if not chaine or len(chaine) > 3:
                    continue
                if any(b[1] - (a[1] + a[3]) > 0.35 * HN for a, b in zip(chaine, chaine[1:])):
                    continue                                   # chiffres éloignés : pas un même nombre
                trouves.add(int("".join(a[2] for a in chaine)))
        if len(trouves) != 1:
            # 28/12 (J69VqzGA8GQ) : écran assombri par le pop-up « Rage Rewards » : « 27 » net à l'œil mais illisible (le fond brun gêne le
            # seuillage). Dernier recours seulement : on ne garde que les pixels turquoise puis on rétablit le contraste (lecture stricte).
            teinte = np.minimum(c16[:, :, 0], c16[:, :, 1]) - c16[:, :, 2]
            v = np.where(teinte > 12, crop_bgr.max(axis=2), 0).astype(np.uint8)
            if v.max():
                lu = _compteur_vue(cv2.normalize(v, None, 0, 255, cv2.NORM_MINMAX), tpl)
                if lu is not None and (not trouves or lu in trouves):      # jamais contre les deux autres vues
                    return [lu]
        return sorted(trouves) if len(trouves) == 1 else []
    except Exception:
        return []


def lire_pourcentage(crop_bgr, tpl=None):
    """25/12 (POC Arise Nexus, Team 2) : `35.04%` petit, tesseract confond 5 / 9 / 3 (lu 39.04). Les gabarits lisent les chiffres (point et
    % ignorés) : 3 à 5 chiffres = pourcentage à 2 décimales. Les deux vues (canal max / min) doivent donner la même valeur, sinon []."""
    cv2, _ = _cv()
    tpl = gabarits() if tpl is None else tpl
    if cv2 is None or not tpl or crop_bgr is None or getattr(crop_bgr, "size", 0) == 0 or crop_bgr.ndim != 3:
        return []
    try:
        trouves = set()
        for v in (crop_bgr.max(axis=2), crop_bgr.min(axis=2)):
            for h in _hauteurs(v):
                big = cv2.resize(v, None, fx=HN / h, fy=HN / h, interpolation=cv2.INTER_CUBIC)
                chaine, _, _ = _chaine(big, tpl)
                if 3 <= len(chaine) <= 5:
                    valeur = int("".join(a[2] for a in chaine)) / 100
                    if valeur <= 100:
                        trouves.add(valeur)
        return sorted(trouves) if len(trouves) == 1 else []
    except Exception:
        return []


def candidat_rage_count(png, config, cadre=None, mode="bords", tpl=None, zones=None):
    """Image Results GB -> valeur unique du Rage Count lue par gabarits, ou None."""
    cv2, _ = _cv()
    zone = (zones or (config.get("gb") or {}).get("zones") or {}).get("rage")
    if cv2 is None or not isinstance(zone, list):
        return None
    try:
        img = cv2.imread(str(png))
        if img is None:
            return None
        if cadre:
            import bandes_noires
            zone = bandes_noires.recaler(zone, cadre, "rage", mode)
        H, W = img.shape[:2]
        x, y, l, h = zone
        vals = lire_compteur(img[max(0, int(y * H)):int((y + h) * H), max(0, int(x * W)):int((x + l) * W)], tpl)
        return vals[0] if len(vals) == 1 else None
    except Exception:
        return None


def zones_results(config, successeur=False, cadre=None, mode="bords"):
    """{nom de zone: [x, y, l, h]} du Results GB (fractions), recalées sur le cadre utile si bandes noires."""
    gb = config.get("gb") or {}
    z = {k: v for k, v in (gb.get("zones") or {}).items() if k in CHAMPS and isinstance(v, list)}
    if successeur:
        z.update({k: v for k, v in (gb.get("zones_successeur") or {}).items() if k in CHAMPS and isinstance(v, list)})
    if cadre:
        import bandes_noires
        z = {k: bandes_noires.recaler(v, cadre, k, mode) for k, v in z.items()}
    return z


def candidats_image(png, config, successeur=False, cadre=None, mode="bords", tpl=None, zones=None):
    """`zones` : zones déjà recalées (format large). Image Results GB -> {champ (player_score, successor_score, hunter_rank_k, final_score): [valeurs candidates]} ; {} si illisible."""
    cv2, _ = _cv()
    if cv2 is None:
        return {}
    try:
        img = cv2.imread(str(png))
        if img is None:
            return {}
        H, W = img.shape[:2]
        sortie = {}
        for nom, (x, y, l, h) in ({k: v for k, v in zones.items() if k in CHAMPS} if zones else zones_results(config, successeur, cadre, mode)).items():
            crop = img[max(0, int(y * H)):int((y + h) * H), max(0, int(x * W)):int((x + l) * W)]
            vals = lire_nombre(crop, tpl, une_vue=nom == "final")      # Final Score turquoise : la 2e vue n'apporte rien
            if nom.startswith("rang_"):      # 21/12 : zone élargie à gauche : la colonne glisse à l'animation et sur téléphone, 1er chiffre coupé
                large = img[max(0, int(y * H)):int((y + h) * H), max(0, int((x - DEBORD * l) * W)):int((x + l) * W)]
                vals = sorted(set(vals) | set(lire_nombre(large, tpl)))
            if nom == "successeur":      # 24/12 (SNG 3KMIQhfvYmg) : les flammes du portrait à gauche font perdre la tête (« 15,4 ») : moitié droite relue
                droite = img[max(0, int(y * H)):int((y + h) * H), max(0, int((x + PORTRAIT_SUCCESSEUR * l) * W)):int((x + l) * W)]
                vals = sorted(set(vals) | set(lire_nombre(droite, tpl)))
            if vals:
                sortie[CHAMPS[nom]] = vals
        return sortie
    except Exception:
        return {}


def reunir(listes):
    """Réunion de plusieurs {champ: [valeurs]} (images d'une même run)."""
    sortie = {}
    for c in listes:
        for k, v in (c or {}).items():
            sortie.setdefault(k, set()).update(v)
    return {k: sorted(v) for k, v in sortie.items()}


def apprendre(exemples_json=DOSSIER / "exemples.json", racine=None, dossier=DOSSIER):
    """Gabarits = moyenne des chiffres découpés sur des écrans dont la somme tombe juste (`exemples.json` :
    {"image": chemin relatif à la racine du dépôt, "successeur": bool, "valeurs": {zone: valeur}}). Une zone n'est apprise que si le
    nombre de composantes « chiffre » est exactement le nombre de chiffres de la valeur. Retourne {chiffre: nombre d'exemples}."""
    cv2, np = _cv()
    racine = Path(racine) if racine else Path(__file__).resolve().parent.parent
    exemples = json.loads(Path(exemples_json).read_text("utf-8"))["exemples"]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from donnees import charger_config
    config = charger_config()
    echantillons = {c: [] for c in "0123456789"}
    for ex in exemples:
        img = cv2.imread(str(racine / ex["image"]))
        H, W = img.shape[:2]
        z = zones_results(config, ex.get("successeur", False))
        for nom, valeur in ex["valeurs"].items():
            x, y, l, h = z[nom]
            v = img[int(y * H):int((y + h) * H), int(x * W):int((x + l) * W)].max(axis=2)
            hs = _hauteurs(v)
            if not hs:
                continue
            big = cv2.resize(v, None, fx=HN / hs[0], fy=HN / hs[0], interpolation=cv2.INTER_CUBIC)
            _, cs = _composantes(big)
            chiffres = sorted(c for c in cs if abs(c[3] - HN) <= 3 and c[2] < HN)
            s = str(valeur)
            if len(chiffres) != len(s):
                continue
            for c, ch in zip(chiffres, s):
                echantillons[ch].append(big[c[1]:c[1] + c[3], c[0]:c[0] + c[2]])
    Path(dossier).mkdir(parents=True, exist_ok=True)
    for ch, l in echantillons.items():
        if l:
            w = int(np.median([e.shape[1] for e in l]))
            moy = np.mean([cv2.resize(e, (w, HN)).astype(np.float32) for e in l], axis=0).astype(np.uint8)
            cv2.imwrite(str(Path(dossier) / f"{ch}.png"), moy)
    _cache.clear()
    return {ch: len(l) for ch, l in echantillons.items()}


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a[:1] == ["apprendre"]:
        print(apprendre())
        return 0
    if a[:1] == ["lire"] and len(a) >= 2:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from donnees import charger_config
        print(json.dumps(candidats_image(a[1], charger_config(), "--successeur" in a), ensure_ascii=False))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
