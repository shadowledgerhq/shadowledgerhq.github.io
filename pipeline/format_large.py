"""21/12 : écran Results GB filmé sur téléphone (image plus large que 16:9 : 1920x878, 1280x656, 2408x1080…). Jusqu'ici `format_ok: False` :
aucune zone lue, donc jamais de dégâts exacts, donc jamais « sûr » (Yuta, ZORO, not rimuru, GFWS, semaine 2026-12-17).

Géométrie mesurée sur 6 vidéos (21/12) : l'interface garde la taille d'un écran 16:9 de même HAUTEUR (fractions verticales identiques).
Horizontalement : la colonne de gauche est collée au bord gauche + un décalage (0 sans encoche, ≈ 0,17 à 0,19 hauteur avec encoche) ; le bloc
Final Score / Rage Count est centré + un petit décalage (0 à 0,05 hauteur) ; le temps de jeu est collé au bord droit. Les deux décalages sont
CHERCHÉS sur l'image : celui où les gabarits de chiffres lisent le plus de chiffres (milieu du plateau). Les valeurs restent des lectures comme
les autres : la somme exacte et la règle des images identiques décident, comme en 16:9."""
RATIO = 16 / 9
RATIO_MAX = 2.45
PAS = 0.01                       # pas de recherche, en hauteurs d'image
COLONNE, CENTRE = (0.0, 0.24), (-0.02, 0.10)
NOMS_CENTRE, NOMS_DROITE = {"final", "rage"}, {"temps"}


def est_large(largeur, hauteur, tolerance=0.02):
    return bool(hauteur) and RATIO + tolerance < largeur / hauteur <= RATIO_MAX


def recaler(zone, nom, ratio, dx_colonne, dx_centre):
    """Zone 16:9 (fractions) -> zone de l'image large (fractions)."""
    x, y, l, h = zone
    xh, lh = x * RATIO, l * RATIO                       # en hauteurs d'image
    if nom in NOMS_CENTRE:
        xh += (ratio - RATIO) / 2 + dx_centre
    elif nom in NOMS_DROITE:
        xh += ratio - RATIO
    elif nom == "boss":
        xh += dx_colonne / 2                            # titre : décalé de la moitié de la colonne
    else:
        xh += dx_colonne
    x2 = max(0.0, xh / ratio)
    return [round(x2, 4), y, round(min(lh / ratio, 1 - x2), 4), h]


def _meilleur(img, zones, noms, bornes, faire):
    """Décalage (hauteurs) qui fait lire le plus de chiffres dans les zones `noms` ; milieu du plateau ; None si rien n'est lu."""
    import chiffres_gb
    H, W = img.shape[:2]
    n = int(round((bornes[1] - bornes[0]) / PAS)) + 1
    notes = []
    for k in range(n):
        dx, total = bornes[0] + k * PAS, 0
        for nom in noms:
            if nom not in zones:
                continue
            x, y, l, h = faire(zones[nom], nom, dx)
            vals = chiffres_gb.lire_nombre(img[int(y * H):int((y + h) * H), int(x * W):int((x + l) * W)], une_vue=True)
            total += max((len(str(v)) for v in vals), default=0)
        notes.append((total, dx))
    haut = max(t for t, _ in notes)
    if not haut:
        return None
    # plus long plateau de la meilleure note
    meilleur, courant = [], []
    for t, dx in notes:
        courant = courant + [dx] if t == haut else []
        if len(courant) > len(meilleur):
            meilleur = courant
    return meilleur[len(meilleur) // 2]


def _chiffres(img, zones, noms):
    import chiffres_gb
    H, W = img.shape[:2]
    total = 0
    for nom in noms:
        x, y, l, h = zones[nom]
        vals = chiffres_gb.lire_nombre(img[int(y * H):int((y + h) * H), int(x * W):int((x + l) * W)], une_vue=True)
        total += max((len(str(v)) for v in vals), default=0)
    return total


def zones_larges(png, standard, successeur, layout="standard"):
    """`standard` / `successeur` : {nom: zone 16:9} des deux mises en page. -> (mise en page, {nom: zone recalée}) pour une image large, ou None
    (illisible, format non large). Mise en page du texte (`layout`) « standard » vérifiée sur l'image : le libellé « Successor Score » est
    souvent perdu par l'OCR et les 6 lignes sont alors lues une ligne trop haut."""
    import chiffres_gb
    cv2, _ = chiffres_gb._cv()
    img = cv2.imread(str(png)) if cv2 is not None else None
    if img is None or not est_large(img.shape[1], img.shape[0]):
        return None
    ratio = img.shape[1] / img.shape[0]
    joueur = lambda v, nom, dx: recaler(v, nom, ratio, dx, 0)
    # colonne : Player's Score (même place dans les deux mises en page) + les lignes de rang, quelle que soit la mise en page
    cherche = {"joueur": standard["joueur"], **{f"s{k}": standard[f"rang_{k}"] for k in (1, 3)},
               **{f"u{k}": successeur[f"rang_{k}"] for k in (1, 2, 3)}}
    colonne = _meilleur(img, cherche, tuple(cherche), COLONNE, joueur)
    centre = _meilleur(img, standard, ("final",), CENTRE, lambda v, nom, dx: recaler(v, nom, ratio, 0, dx))
    if colonne is None and centre is None:
        return None
    centre = centre if centre is not None else (colonne or 0) / 4
    faire = lambda z: {k: recaler(v, k, ratio, colonne or 0.0, centre) for k, v in z.items()}
    std, suc = faire(standard), faire(successeur)
    if layout != "successeur":
        rangs = [f"rang_{k}" for k in range(1, 7)]
        if _chiffres(img, suc, rangs) > _chiffres(img, std, rangs):
            layout = "successeur"
    return layout, (suc if layout == "successeur" else std)
