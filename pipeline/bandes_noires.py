"""06/12 (G800ZYLetno, client espagnol filmé au format ~2:1) : image 16:9 dont le jeu n'occupe qu'une bande, avec des bandes
noires en haut et en bas. Les zones de lecture (fractions de l'image 16:9) tombaient à côté des valeurs : elles sont recalées
sur le cadre utile. Seules les bandes horizontales (haut/bas) sont prises en compte : des bords gauche/droite sombres sont
fréquents sur des écrans pleins (vignette du jeu), jamais une preuve. Fonctions pures, Pillow seul ; jamais d'exception (None)."""

SEUIL = 18            # pixel « noir » : niveau de gris (0-255) au plus égal à ce seuil
PART_CLAIRE_MAX = 0.3  # une ligne de bande noire : au plus 30 % de pixels clairs (un avatar de streamer peut déborder sur la bande)
CADRE_MIN = 0.6       # cadre utile d'au moins 60 % de la hauteur (sinon image presque noire : jamais recalé)
MIN_FRAC = 0.02       # bande d'au moins 2 % de la hauteur
ECART_MAX = 0.03      # bandes haut/bas à peu près symétriques
LARGEUR_ANALYSE = 320


def _gris(img):
    try:
        from PIL import Image
        if isinstance(img, (str, bytes)) or hasattr(img, "__fspath__"):
            with Image.open(img) as im:
                g = im.convert("L")
                g.load()
        else:
            g = img.convert("L")
        if g.size[0] > LARGEUR_ANALYSE:
            g = g.resize((LARGEUR_ANALYSE, max(1, round(g.size[1] * LARGEUR_ANALYSE / g.size[0]))))
        return g
    except Exception:
        return None


def _bandes(parts):
    """(début, fin) : nombre de lignes noires au début et à la fin d'une suite de parts de pixels clairs."""
    n = len(parts)
    debut = next((i for i, v in enumerate(parts) if v > PART_CLAIRE_MAX), n)
    fin = next((i for i, v in enumerate(reversed(parts)) if v > PART_CLAIRE_MAX), n)
    return debut, fin


def cadre_utile(img):
    """(x, y, largeur, hauteur) du cadre utile en fractions de l'image si des bandes noires symétriques l'entourent, sinon None
    (image pleine, image presque noire, bande d'un seul côté, bandes gauche/droite : jamais recalé)."""
    g = _gris(img)
    if g is None:
        return None
    w, h = g.size
    px = g.load()
    lignes = [sum(px[x, y] > SEUIL for x in range(w)) / w for y in range(h)]
    haut, bas = _bandes(lignes)
    if haut + bas >= h:
        return None                                   # image toute noire (transition)
    fh, fb = haut / h, bas / h
    if min(fh, fb) < MIN_FRAC or abs(fh - fb) > ECART_MAX or 1 - fh - fb < CADRE_MIN:
        return None
    return (0.0, round(fh, 4), 1.0, round(1 - fh - fb, 4))


MARGE = 0.012                     # élargissement horizontal (fraction de l'image) de chaque côté, sauf compteurs
# 24/12 (jPHESmPiuXQ, El Monarca) : bande noire à gauche en plus du haut/bas, l'interface est décalée d'environ 4 % vers la droite et la fin
# des grands nombres de la colonne de gauche sortait de la zone (« 13.849.624.69 ») : ces zones sont élargies vers la droite.
MARGE_DROITE = 0.045
COLONNE_GAUCHE = {"joueur", "rang_1", "rang_2", "rang_3", "rang_4", "rang_5", "rang_6"}
SANS_MARGE = {"rage", "hud_rage", "g1_rc", "g2_rc", "challenge", "total_rage"}     # compteur court collé à un grand nombre


def recaler(zone, cadre, nom=None, mode="bords"):
    """Zone (fractions de l'image 16:9 pleine) -> même zone dans le cadre utile. L'interface du jeu est réduite du rapport de
    hauteur `s` du cadre. Mode `bords` (client au format large, interface collée aux bords : G800ZYLetno) : colonne de gauche
    contre le bord gauche, bloc du score au centre, temps à droite (ancrage d'après le centre de la zone : < 35 % gauche,
    > 65 % droite, sinon centre). Mode `centre` (interface dans une zone 16:9 centrée :
    JypGHz1DBZg) : tout est réduit vers le centre. Zone élargie de `MARGE` de chaque côté (position approchée)."""
    if not cadre:
        return zone
    _, cy, _, ch = cadre
    x, y, l, h = zone
    milieu = x + l / 2
    ancrage = "centre" if mode == "centre" else ("gauche" if milieu < 0.35 else "droite" if milieu > 0.65 else "centre")
    if ancrage == "gauche":
        x2 = x * ch
    elif ancrage == "droite":
        x2 = 1 - (1 - x) * ch
    else:
        x2 = 0.5 + (x - 0.5) * ch
    l2 = l * ch
    marge = 0 if nom in SANS_MARGE else MARGE
    x2, l2 = max(0.0, x2 - marge), l2 + 2 * marge
    if ancrage == "gauche" and nom in COLONNE_GAUCHE:
        l2 += MARGE_DROITE
    l2 = min(l2, 1 - x2)
    return [round(x2, 4), round(cy + y * ch, 4), round(l2, 4), round(h * ch, 4)]
