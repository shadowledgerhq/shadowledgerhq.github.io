"""21/12 : écran RESULT du BOT lu par les GABARITS de chiffres du jeu (`chiffres_gb`), en plus de tesseract, sur tous les formats d'image.

Pourquoi (semaine 2026-12-17, 1 BOT sûre sur 16) : l'écran était VU sur 12 vidéos, mais tesseract perdait le temps de jeu, le bandeau du bas ou
une phase, et les zones n'existaient qu'en 16:9 (téléphones, Shorts verticaux : rien). La police est celle du Results GB : les gabarits lisent
les 5 temps de l'écran (3 phases, bandeau, temps de jeu).

`trouver(img, config)` : zones {phases, temps_jeu, bandeau} en fractions de l'image entière, d'après la zone de jeu trouvée :
- 16:9 : zones de `config.bot.zones_lecture` ; bandes noires haut/bas : zone utile ;
- plus large que 16:9 (téléphone) : interface à l'échelle de la HAUTEUR (`format_large.recaler`), colonne de gauche décalée (encoche) cherchée ;
- vertical (Short) : bande de jeu cherchée (formats de téléphone usuels, toute position), retenue si >= 2 phases croissantes y sont lues.
`lire` : lectures PAR VUE (canal max, min, min(G,B), turquoise) de chaque zone ; elles s'ajoutent aux variantes tesseract dans le vote existant
(`ocr_ecrans.zones_bot_lues`, accord >= 2) : barre « sûr » inchangée. Sans OpenCV : rien, jamais d'exception."""
import re

import chiffres_gb
import format_large

RATIO = 16 / 9
BANDEAU = [0.088, 0.892, 0.085, 0.05]
RATIOS_VERTICAL = (RATIO, 2.0, 2.1667, 2.2222)
SEP_MIN, INTERNE_MAX = 0.24, 0.26        # écarts (en hauteurs de chiffre) : autour de « : » et « . » (0,33-0,47) ; dans un groupe (0,03-0,17)


def _vues(crop):
    _, np = chiffres_gb._cv()
    c = crop.astype(np.int16)
    gb = np.minimum(c[:, :, 0], c[:, :, 1])
    turquoise = np.clip(2 * (gb - c[:, :, 2]), 0, 255)
    vues = [v.astype(np.uint8) for v in (crop.max(axis=2), crop.min(axis=2), gb, turquoise)]
    # 23/12 (9Kdg4w54C1s) : la phase 3, en turquoise sur fond de cheveux, n'était lue que dans UNE vue sur 4 (min(G,B)) : l'accord à 2 lectures manquait,
    # la vidéo restait « instable ». 5e vue : relief local (top-hat) de min(G,B), qui isole le chiffre clair du fond. Le vote (accord >= 2) est inchangé.
    cv2, _ = chiffres_gb._cv()
    n = int(crop.shape[0] * 0.45) | 1
    vues.append(cv2.morphologyEx(vues[2], cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (n, n))))
    return vues


def _format(chaine, groupes):
    """« 0013227 » + écarts -> « 00:13.227 » (`groupes` (2, 2, 3)) ou « 00:13 » (2, 2) ; None à la moindre entorse au format."""
    n = sum(groupes)
    if len(chaine) < n:
        return None
    hn = chiffres_gb.HN
    if len(chaine) > n:                       # lettres du libellé lues comme des chiffres : tolérées seulement si elles sont loin
        a, b = chaine[-n - 1], chaine[-n]
        if b[1] - (a[1] + a[3]) < 0.6 * hn:
            return None
        chaine = chaine[-n:]
    ecarts = [(b[1] - (a[1] + a[3])) / hn for a, b in zip(chaine, chaine[1:])]
    coupes, k = set(), 0
    for g in groupes[:-1]:
        k += g
        coupes.add(k - 1)
    for i, e in enumerate(ecarts):
        if (i in coupes and not SEP_MIN <= e <= 0.75) or (i not in coupes and e > INTERNE_MAX):
            return None
    if min(e for i, e in enumerate(ecarts) if i in coupes) <= max(e for i, e in enumerate(ecarts) if i not in coupes) + 0.05:
        return None
    s = "".join(c[2] for c in chaine)
    if int(s[2:4]) > 59 or int(s[:2]) > 5:             # un chrono BOT dure moins de 3 min : « 10:29 » = 1er zéro mal lu
        return None
    return f"{s[:2]}:{s[2:4]}" + (f".{s[4:]}" if n == 7 else "")


def lire_zone(img, zone, groupes=(2, 2, 3), une_vue=None):
    """Lectures d'une zone (fractions), une par vue lisible."""
    cv2, _ = chiffres_gb._cv()
    tpl = chiffres_gb.gabarits()
    H, W = img.shape[:2]
    x, y, l, h = zone
    crop = img[max(0, int(y * H)):int((y + h) * H), max(0, int(x * W)):int((x + l) * W)]
    if not tpl or crop.size == 0:
        return []
    vues = _vues(crop)
    sortie = []
    for v in vues if une_vue is None else [vues[une_vue]]:
        for haut in chiffres_gb._hauteurs(v):
            f = chiffres_gb.HN / haut
            chaine, _, _ = chiffres_gb._chaine(cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC), tpl)
            t = _format(chaine, groupes)
            if t:
                sortie.append(t)
                break
    return sortie


def _dans(zone, cadre):
    """Zone (fractions du cadre) -> fractions de l'image entière."""
    x, y, l, h = zone
    cx, cy, cl, ch = cadre
    return [cx + x * cl, cy + y * ch, l * cl, h * ch]


def _zones(config, ratio, dx, cadre):
    cfg = (config.get("bot") or {}).get("zones_lecture") or {}
    if abs(ratio - RATIO) <= 0.02:
        faire = lambda z, nom: list(z)
    else:
        faire = lambda z, nom: format_large.recaler(z, nom, ratio, dx, 0)
    return {"phases": [_dans(faire(z, "phase"), cadre) for z in cfg["phases"]], "temps_jeu": _dans(faire(cfg["temps_jeu"], "temps"), cadre),
            "bandeau": _dans(faire(BANDEAU, "bandeau"), cadre)}


def _note(img, zones):
    """Nombre de phases lues et croissantes (vue min(G, B), sinon turquoise : dernière phase)."""
    lues = []
    for z in zones["phases"]:
        t = (lire_zone(img, z, une_vue=2) or lire_zone(img, z, une_vue=3) or [None])[0]
        if t and (not lues or t > lues[-1]):
            lues.append(t)
    return len(lues)


def trouver(img, config):
    """Zones de l'écran RESULT du BOT dans l'image, ou None (format inconnu ou, hors 16:9, moins de 2 phases lisibles)."""
    H, W = img.shape[:2]
    ratio = W / H
    pleine = (0.0, 0.0, 1.0, 1.0)
    if abs(ratio - RATIO) <= 0.02:
        z = _zones(config, RATIO, 0, pleine)
        if _note(img, z) >= 2:
            return z
        cotes = _cadre_cotes(img)
        if cotes and 1.0 <= (cotes[2] * W) / H < RATIO - 0.05:
            etroit = _etroit(img, config, cotes)
            if etroit:
                return etroit
        if cadre:
            large = _large(img, config, W / (cadre[3] * H), cadre)
            if large:
                return large
        return z
    if format_large.est_large(W, H):
        return _large(img, config, ratio, pleine)
    if ratio < 1:
        return _vertical(img, config)
    if 1.0 <= ratio < RATIO - 0.05:
        return _etroit(img, config, pleine)
    return None


# 23/12 (SJGCu1iH6W8, iPad) : écran RESULT en 4:3 (rapport ~1,46), calé sur la capture fournie par Alexis (952x653 : Phase1 03.732, Phase2 07.390, Phase3
# 13.786, temps de jeu 13, MOByt 1er, cadre doré sur la 1re ligne). Les zones du 16:9 ne tombent pas sur les chiffres : recherche d'un petit jeu de zones.
ETROIT_PHASES = [0.205, 0.235, 0.115, 0.060]          # x, y de la 1re phase, largeur, hauteur (fractions du cadre)
ETROIT_PAS = 0.066                                    # écart entre les lignes de phase
ETROIT_TEMPS = [0.895, 0.035, 0.085, 0.055]
ETROIT_BANDEAU = [0.098, 0.808, 0.075, 0.045]
ETROIT_LIGNE2 = 0.106


def _zones_etroit(dx, dy, echelle, cadre):
    x, y, l, h = ETROIT_PHASES
    phases = [_dans([x + dx, y + dy + k * ETROIT_PAS * echelle, l, h], cadre) for k in range(3)]
    return {"phases": phases, "temps_jeu": _dans(ETROIT_TEMPS, cadre), "bandeau": _dans(ETROIT_BANDEAU, cadre)}


def _etroit(img, config, cadre):
    """Écran plus étroit que le 16:9 (iPad, 4:3) : jeu de zones retenu = le plus de phases croissantes lues, la 3e en turquoise d'abord, puis le milieu
    des essais équivalents. Aucun jeu à moins de 2 phases lues (jamais une preuve sans chiffres)."""
    essais = []
    for echelle in (0.9, 1.0, 1.1):
        for dy in [i * 0.01 for i in range(-4, 5)]:
            for dx in (-0.03, -0.015, 0.0, 0.015, 0.03):
                z = _zones_etroit(dx, dy, echelle, cadre)
                n = _note(img, z)
                if n >= 2:
                    essais.append((n, bool(lire_zone(img, z["phases"][2], une_vue=3)), z))
    if not essais:
        return None
    haut = max((n, t) for n, t, _ in essais)
    bons = [z for n, t, z in essais if (n, t) == haut]
    z = bons[len(bons) // 2]
    # ligne du joueur (cadre doré) : 1re ligne du classement, ou 2e si c'est elle qui est dorée
    x0, y0, cl, ch = cadre
    H, W = img.shape[:2]
    bx, by = ETROIT_BANDEAU[0], ETROIT_BANDEAU[1]

    def dore(a, b):
        c = img[int((y0 + a * ch) * H):int((y0 + b * ch) * H), int((x0 + 0.030 * cl) * W):int((x0 + 0.037 * cl) * W)].astype(int)
        return int(((c[:, :, 2] > 180) & (c[:, :, 2] - c[:, :, 0] > 40)).sum()) if c.size else 0
    if dore(by + ETROIT_LIGNE2 - 0.043, by + ETROIT_LIGNE2 + 0.06) >= 30 and dore(by - 0.043, by + 0.06) == 0:
        z["bandeau"] = _dans([bx, by + ETROIT_LIGNE2, ETROIT_BANDEAU[2], ETROIT_BANDEAU[3]], cadre)
    return z


def _cadre_cotes(img):
    """(x, y, l, h) du jeu quand des bandes noires SYMÉTRIQUES l'encadrent à gauche et à droite (tablette dans une vidéo 16:9), sinon None."""
    _, np = chiffres_gb._cv()
    noire = (img.max(axis=2) > 18).mean(axis=0) <= 0.3
    W = img.shape[1]
    g = int(np.argmin(noire)) if noire[0] else 0
    d = int(np.argmin(noire[::-1])) if noire[-1] else 0
    if min(g, d) < 0.04 * W or abs(g - d) > 0.03 * W or (W - g - d) / W < 0.6:
        return None
    return (g / W, 0.0, (W - g - d) / W, 1.0)


def _cadre_noir(img):
    try:
        import bandes_noires
        from PIL import Image
        return bandes_noires.cadre_utile(Image.fromarray(img[:, :, ::-1]))
    except Exception:
        return None


def _large(img, config, ratio, cadre):
    """Colonne de gauche décalée de 0 à 0,24 hauteur (encoche du téléphone) : milieu du plateau où le plus de phases sont lues."""
    if ratio <= RATIO + 0.02:
        z = _zones(config, RATIO, 0, cadre)
        return z if _note(img, z) >= 2 else None
    notes = [(_note(img, _zones(config, ratio, k / 50, cadre)), k / 50) for k in range(0, 13)]
    haut = max(n for n, _ in notes)
    if haut < 2:
        return None
    bons = [dx for n, dx in notes if n == haut]
    return _zones(config, ratio, bons[len(bons) // 2], cadre)


def _vertical(img, config, ancre=2):
    """Short : le jeu occupe une bande sur toute la largeur. Bande retenue : le plus de phases lues, puis la 3e phase lue en turquoise (sinon la
    bande décalée d'une ligne, « phase 2, phase 3, rien », vaudrait autant), puis le milieu du plateau."""
    H, W = img.shape[:2]
    essais = []
    for r in RATIOS_VERTICAL:
        h = W / r / H                                   # hauteur de la bande, en fraction de l'image
        if h >= 1:
            continue
        pas = 0.01 * h
        for dx in ((0.0,) if abs(r - RATIO) < 0.02 else (0.0, 0.09, 0.18)):
            for k in range(int((1 - h) / pas) + 1):
                z = _zones(config, r, dx, (0.0, k * pas, 1.0, h))
                if not lire_zone(img, z["phases"][ancre], une_vue=3 if ancre == 2 else 2):
                    continue
                n = _note(img, z)
                if n >= 2:
                    essais.append((n, z))
        if any(n == 3 for n, _ in essais):
            break
    if not essais:                                      # 3e phase illisible en turquoise : bande calée sur la phase 1
        return _vertical(img, config, 0) if ancre == 2 else None
    haut = max(n for n, _ in essais)
    bons = [z for n, z in essais if n == haut]
    return bons[len(bons) // 2]


PAS_LIGNES = 96 / 720          # écart vertical (fraction de la hauteur) entre les deux lignes du classement du bas, écran 16:9


def _ligne_surlignee(img, bandeau):
    """23/12 (9Kdg4w54C1s) : le classement du bas montre 2 lignes ; le cadre doré marque celle du joueur, EN BAS ou EN HAUT selon l'instant (animation). Le
    bandeau (= dernière phase) lu sur l'autre ligne (le temps d'un autre joueur, 16.679 pour 16.558) faisait écarter une phase 3 juste. Retourne le
    décalage vertical (0 ou -PAS_LIGNES) de la ligne dorée, 0 si le doute persiste (comportement d'avant). Écran 16:9 entier seulement."""
    H, W = img.shape[:2]
    if abs(W / H - RATIO) > 0.02:
        return 0
    x, y = bandeau[0], bandeau[1]

    def dore(y0, y1):
        c = img[max(0, int(y0 * H)):int(y1 * H), int((x - 0.060) * W):int((x - 0.054) * W)].astype(int)
        return int(((c[:, :, 2] > 180) & (c[:, :, 2] - c[:, :, 0] > 40)).sum()) if c.size else 0
    bas, haut = dore(y - 0.054, y + 0.066), dore(y - 0.054 - PAS_LIGNES, y + 0.066 - PAS_LIGNES)
    return -PAS_LIGNES if haut >= 30 and bas == 0 else 0


def _temps_rentre(img, zones):
    """28/12 (c6DKmn9HJM0, téléphone 1920x888) : sur un écran large à encoche, le bord DROIT est rentré lui aussi (≈ 0,18 hauteur), le temps de jeu n'est
    pas collé au bord. Zone glissée vers la gauche ; la valeur n'est retenue que si toutes les positions lisibles disent la même chose (le contrôle
    « temps de jeu = dernière phase » s'applique ensuite, inchangé)."""
    H, W = img.shape[:2]
    if W / H <= RATIO + 0.02:
        return []
    x, y, l, h = zones["temps_jeu"]
    lus = []
    for k in range(1, 25):
        z = [x - k * 0.01 * H / W, y, l, h]
        lu = lire_zone(img, z, (2, 2))
        if lu:
            lus.append((lu, z))
    if not lus or len({v[0] for v, _ in lus}) != 1:
        return []
    zones["temps_jeu"] = lus[len(lus) // 2][1]
    return lus[len(lus) // 2][0]


def _bandeau_du_joueur(img, zones, phases):
    """29/12 (9DAtNY4QVw0, écran à bandes) : deux lignes de classement en bas, le cadre du joueur pas toujours repéré à la couleur. Si la ligne lue ne
    donne pas la dernière phase et que l'AUTRE ligne la donne au millième près, c'est celle du joueur. Sinon rien ne change (le désaccord reste)."""
    lu = lire_zone(img, zones["bandeau"])
    derniere = phases[-1][0] if phases and phases[-1] else None
    if derniere is None or not lu or lu[0] == derniere:
        return lu
    x, y, l, h = zones["bandeau"]
    for dy in (ETROIT_LIGNE2, -ETROIT_LIGNE2, PAS_LIGNES, -PAS_LIGNES):
        if 0 <= y + dy <= 1 - h:
            autre = lire_zone(img, [x, y + dy, l, h])
            if autre and autre[0] == derniere:
                zones["bandeau"] = [x, round(y + dy, 4), l, h]
                return autre
    return lu


def lire_image(png, config):
    """{"zones": …, "phases": [[lectures par vue] × 3], "temps_jeu": [...], "bandeau": [...]} ou None."""
    cv2, _ = chiffres_gb._cv()
    if cv2 is None:
        return None
    try:
        img = cv2.imread(str(png))
        zones = trouver(img, config) if img is not None else None
        if not zones:
            return None
        dy = _ligne_surlignee(img, zones["bandeau"])
        if dy:
            zones["bandeau"] = [zones["bandeau"][0], round(zones["bandeau"][1] + dy, 4), *zones["bandeau"][2:]]
        temps = lire_zone(img, zones["temps_jeu"], (2, 2))
        if not temps:
            temps = _temps_rentre(img, zones)
        phases = [lire_zone(img, z) for z in zones["phases"]]
        return {"zones": zones, "phases": phases, "temps_jeu": temps, "bandeau": _bandeau_du_joueur(img, zones, phases)}
    except Exception:
        return None


def ressemble(png, config):
    """Test rapide (sans tesseract) du balayage : au moins 2 phases croissantes lues au format strict mm:ss.mmm."""
    lu = lire_image(png, config)
    if not lu:
        return False
    vals = [v[0] for v in lu["phases"] if v and re.fullmatch(r"\d\d:\d\d\.\d{3}", v[0])]
    return len(vals) >= 2 and all(b > a for a, b in zip(vals, vals[1:]))
