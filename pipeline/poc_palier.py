"""SPEC v40 : écran Results du POC refonte (« Power of Calamity Tier N Team M »).

Lecture ANCRÉE sur les libellés : la mise en page de l'écran suit la HAUTEUR de la vidéo (cartes de 394 unités de large, quel que
soit le format ; marge gauche variable selon l'appareil), des fractions fixes ne tiennent donc pas. Les mots de l'image entière
(`outils.boites`) donnent les ancres : les 3 ou 4 libellés « … Contribution » (Player, [Successor], Hunter, Total) et la ligne
« Team 1 / Team 2 » du bas ; chaque valeur est ensuite lue dans une zone calculée à partir de l'ancre (unité = largeur du mot
« Contribution » / 134, échelle de référence 900 px de haut), sous plusieurs prétraitements. Les contrôles (a)(b)(c) de la SPEC
départagent les variantes d'OCR et décident du `sûr`.

`outils` : `dimensions(png)`, `boites(png)`, `recadrer_px(png, x, y, largeur, hauteur, echelle, seuil)`, `ocr(png, langues, psm, timeout, extra)`
(`pc.Outils`)."""
import re
import tempfile
import statistics
from itertools import product
from pathlib import Path

REF_CONTRIBUTION = 134.0           # largeur du mot « Contribution » à 900 px de haut
VARIANTES = ((3, 140), (3, 170), (3, None))                      # 1er étage (contributions) : chiffres tels que lus
# 2e étage si un contrôle échoue : prétraitements de plus, dont des lectures « nettoyées » (4e valeur : ne garder que les composantes de
# la hauteur d'un chiffre ; le portrait clair derrière un nombre brouille l'OCR brut, mais le nettoyage abîme parfois un nombre
# lu sans souci : les deux séries sont donc gardées, l'union des candidats est départagée par le contrôle c)
VARIANTES_PLUS = ((3, 140, False, True), (3, 170, False, True), (3, 190, False, True), (4, 150, False, True),
                  (4, 120), (3, 100), (3, 190), (3, 210), (2, 150), (3, 160, True), (3, 200, True))
VARIANTES_BAS = VARIANTES + VARIANTES_PLUS[4:] + ((2, None), (2, 130), (2, 170))      # Rank Score / objectif : sans nettoyage (les petits chiffres préfèrent l'échelle 2)
CHIFFRES = ["-c", "tessedit_char_whitelist=0123456789,."]
CHIFFRES_POURCENT = ["-c", "tessedit_char_whitelist=0123456789,.%"]
CHIFFRES_TEMPS = ["-c", "tessedit_char_whitelist=0123456789:"]
TOLERANCE_RANK = 100               # contrôle (a)
TOLERANCE_POURCENT = 0.05          # contrôle (b)
NOTE_PREFIXE = "contrôle POC palier : "
_STRICT = re.compile(r"(?<![\d.,])\d{1,3}(?:[.,]\d{3})*(?![\d.,])")
# 22/12 (en_FV2u_AyE) : « Tier 19 Team 2 » lu « Ter 19 », « Ther 19 », « gier 19 » par tesseract : repli tolérant sur « ?er N Team M » ; le palier lu est de toute façon
# validé par le contrôle (a) (Rank Score = 1e6 × (palier − 1 + Goal %/100)), un palier faux ne passe pas.
_TITRE = re.compile(r"(?:t[il1]|[a-z]{1,4})er\s*(\d{1,2})\s*team\s*([12])", re.IGNORECASE)


_TITRE_KO = re.compile(r"(?:권좌)?(\d{1,2})단계([12])팀")
_KO_CONTRIB = re.compile(r"[기끼][여어]도")           # 기여도 ; 여/어 confondus
_KO_SIGNAUX = ("재앙의권좌", "랭킹점수", "달성률")
REF_HAUTEUR = 900.0                # hauteur de l'image de référence (`REF_CONTRIBUTION`, `DECALAGES`) : u = hauteur / 900 sans mot anglais lu


def sans_espaces(texte):
    return re.sub(r"\s+", "", texte or "")


def detecter_coreen(texte):
    """(v46) Écran de palier en coréen : `기여도` ≥ 2 fois (espaces ignorés, 여/어 confondus) ou `재앙의 권좌` / `랭킹 점수` / `달성률` lu."""
    t = sans_espaces(texte)
    if len(_KO_CONTRIB.findall(t)) >= 2:
        return True
    ancien = "이번" in t and "스코어" in t        # Results du POC d'avant la refonte (« 재앙의 권좌 », 플레이어/계승자 스코어, 이번 기록) : pas un palier
    return not ancien and any(k in t for k in _KO_SIGNAUX)


def detecter(texte):
    """Écran de palier : client anglais (≥ 2 libellés « Contribution », OCR abîmé toléré, et un signal propre au mode) ou coréen (v46)."""
    b = re.sub(r"[^a-z]", "", (texte or "").lower())
    return (b.count("contribut") >= 2 and any(k in b for k in ("tier", "goalprog", "ranksc", "calam"))) or detecter_coreen(texte)


# --- lecture des valeurs -----------------------------------------------------------------------

def nombres(texte):
    """Nombres à groupes de milliers stricts (`6,177,875,929,148`, `0`) lus dans un texte, dans l'ordre."""
    sortie = []
    for m in _STRICT.finditer((texte or "").replace(" ", "")):
        sortie.append(int(re.sub(r"[.,]", "", m.group(0))))
    return sortie


def pourcentage(texte):
    """Premier pourcentage du texte (`39.02%`, `39,02`) ; `3902%` (point perdu) est rétabli. None si absent ou > 100."""
    t = (texte or "").replace(" ", "")
    m = re.search(r"(\d{1,3})[.,](\d{1,2})", t)
    if m:
        v = float(f"{m.group(1)}.{m.group(2)}")
    else:
        m = re.search(r"(\d{3,5})%?", t)
        if not m:
            return None
        ch = m.group(1)
        v = float(f"{ch[:-2]}.{ch[-2:]}")
    return v if 0 <= v <= 100 else None


def _nettoyer(png):
    """Garde les composantes connexes de la hauteur d'un chiffre (texte noir sur blanc après seuil) : retire portrait, cadre, points isolés.
    Sans opencv : image inchangée. Modifie le fichier en place."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return
    im = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
    if im is None:
        return
    _, b = cv2.threshold(im, 127, 255, cv2.THRESH_BINARY_INV)
    n, lab, st, _ = cv2.connectedComponentsWithStats(b, 8)
    haut = im.shape[0]
    cand = [(i, st[i]) for i in range(1, n) if 0.28 * haut <= st[i][3] <= 0.95 * haut]
    if not cand:
        return
    hs = sorted(int(c[1][3]) for c in cand)
    mode = hs[len(hs) // 2]
    garde = np.zeros_like(b)
    for i, c in cand:
        if 0.7 * mode <= c[3] <= 1.35 * mode and c[2] <= 1.1 * c[3]:
            garde[lab == i] = 255
    cv2.imwrite(str(png), cv2.copyMakeBorder(255 - garde, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=255))


POURCENTS = ("goal", "t1", "t2", "t1b", "t2b", "reste")


def _gabarits_devant(valeurs_gabarits, valeurs_lues, maximum):
    """Candidats : d'abord ce que les gabarits ont lu (25/12 : jamais coupé par la limite des plus votés de tesseract), puis le vote."""
    g = [v for v in dict.fromkeys(valeurs_gabarits) if v is not None]
    return g + [v for v in _candidats(valeurs_lues, maximum) if v not in g]


def _lectures_gabarits(png, zones):
    """22/12 (semaine 17/12 : 3 POC non sûres sur 3 alors que l'écran se lit à l'œil, tesseract confondait des chiffres) : les nombres à virgules
    des zones (contributions, total, Rank Score) sont AUSSI lus par les gabarits de chiffres du jeu (`chiffres_gb`), police identique à celle du
    Results GB. Chaque valeur candidate devient un texte « 1,234,567 » ajouté aux lectures de tesseract : le vote et les contrôles (a)(b)(c)
    (somme des contributions = total) décident comme avant, la barre « sûr » est inchangée. Sans OpenCV : rien."""
    try:
        import chiffres_gb
        cv2, _ = chiffres_gb._cv()
        if cv2 is None:
            return {}
        img = cv2.imread(str(png))
        tpl = chiffres_gb.gabarits()
        if img is None or not tpl:
            return {}
        h_img, l_img = img.shape[:2]
        sortie = {}
        for nom, (x, y, w, h, _extra) in zones.items():
            if nom not in ("player", "successor", "hunter_1", "hunter_2", "hunter_3", "total", "rank_score") + POURCENTS:
                continue
            x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(l_img, int(x + w)), min(h_img, int(y + h))
            if x1 - x0 < 10 or y1 - y0 < 10:
                continue
            if nom in POURCENTS:
                sortie[nom] = [f"{v:.2f}%" for v in chiffres_gb.lire_pourcentage(img[y0:y1, x0:x1], tpl)]
                continue
            sortie[nom] = [f"{v:,}" for v in chiffres_gb.lire_nombre(img[y0:y1, x0:x1], tpl)]
        return sortie
    except Exception:
        return {}


def _lire_zone(outils, png, x, y, largeur, hauteur, extra, psm=7, variantes=VARIANTES, langues="eng", timeout=40):
    """Textes d'une zone (pixels) sous chaque prétraitement ; "" si une lecture échoue."""
    textes = []
    for echelle, seuil, *reste in variantes:
        try:
            petit = outils.recadrer_px(png, x, y, largeur, hauteur, echelle, seuil, bool(reste and reste[0]))
            if len(reste) > 1 and reste[1] and seuil:
                _nettoyer(petit)
            textes.append(outils.ocr(petit, langues, psm, timeout, extra) or "")
            Path(petit).unlink(missing_ok=True)
        except Exception:      # OcrTropLent, RuntimeError : lecture perdue, jamais bloquante
            textes.append("")
    return textes


def _candidats(valeurs, maximum=2):
    """Valeurs distinctes lues (non None), les plus fréquentes d'abord."""
    vus = {}
    for v in valeurs:
        if v is not None:
            vus[v] = vus.get(v, 0) + 1
    return [v for v, _ in sorted(vus.items(), key=lambda kv: -kv[1])][:maximum]


# --- ancres ---------------------------------------------------------------------------------------

# Décalage vertical (unités de référence) des libellés de la colonne gauche par rapport à « Player Contribution », selon la mise en page.
DECALAGES = {"successeur": {"player": 0, "successor": 124, "hunter": 245, "total": 565},
             "standard": {"player": 0, "hunter": 125, "total": 442}}
_ROLES = (("player", re.compile(r"(?i)^pla[yv]|^플레이")), ("successor", re.compile(r"(?i)^succ|^계승")), ("hunter", re.compile(r"(?i)^hunt|^헌터")),
          ("total", re.compile(r"(?i)^tota|^[총충]$")))
LARGEUR_ROLE = {"player": 65.0, "successor": 102.0, "hunter": 74.0, "total": 52.0}      # largeur du mot à l'échelle de référence


def repere(mots, largeur_img, hauteur_img=None):
    """(mise en page, x gauche, y de « Player Contribution », unité) d'après les libellés de la colonne gauche, ou None.
    Les mots Player / Successor / Hunter / Total et les « Contribution » (sans nom) donnent chacun un y de « Player » implicite
    dans chaque mise en page ; la mise en page retenue est celle où ces y concordent le mieux (≥ 2 libellés)."""
    gauche = [m for m in mots if m[1] < 0.6 * largeur_img]
    nommes = []
    for m in gauche:
        for role, rx in _ROLES:
            if rx.match(m[0]):
                nommes.append((role, m))
                break
    contribs = [m for m in gauche if m[0].lower().startswith(("contri", "contr1"))]
    echelles = [m[3] / REF_CONTRIBUTION for m in contribs if m[0].lower().startswith("contribution")] + \
               [m[3] / LARGEUR_ROLE[r] for r, m in nommes if r in LARGEUR_ROLE and m[0].isascii()]
    par_hauteur = False
    if not echelles and hauteur_img and nommes:      # v46 : libellés coréens (largeurs de mots non étalonnées) : la mise en page suit la hauteur de la vidéo
        echelles, par_hauteur = [hauteur_img / REF_HAUTEUR], True
    if not echelles:
        return None
    u_mots = max(0.3, statistics.median(echelles))
    meilleur = None
    for nom, decal in DECALAGES.items():
        if nom == "standard" and any(r == "successor" for r, _ in nommes):
            continue
        u = u_mots
        if par_hauteur:          # 24/12 (DgJ9oZz6L_Y, coréen) : interface plus grande que la référence à cette hauteur : l'unité est
            ratios = [(b[2] - a[2]) / (decal[rb] - decal[ra]) for ra, a in nommes for rb, b in nommes      # mesurée entre les libellés
                      if ra in decal and rb in decal and decal[rb] - decal[ra] > 0]
            if ratios and 0.75 * u_mots < statistics.median(ratios) < 1.35 * u_mots:
                u = statistics.median(ratios)
        implicites = [m[2] - decal[r] * u for r, m in nommes if r in decal]
        if not implicites:
            continue
        ref = statistics.median(implicites)
        # « Contribution » sans nom : rattaché au rôle le plus proche de sa hauteur dans cette mise en page
        extra = []
        for m in contribs:
            if any(abs(m[2] - n[2]) < 10 * u and abs(m[1] - n[1]) < 160 * u for _, n in nommes):
                continue
            plus_proche = min(decal.items(), key=lambda kv: abs(ref + kv[1] * u - m[2]))
            if abs(ref + plus_proche[1] * u - m[2]) < 22 * u:
                extra.append(m[2] - plus_proche[1] * u)
        tous = implicites + extra
        if len(tous) < 2:
            continue
        ecart = statistics.pstdev(tous)
        if meilleur is None or ecart < meilleur[0] - 1e-6 or (abs(ecart - meilleur[0]) < 1e-6 and nom == "successeur"):
            meilleur = (ecart, nom, statistics.median(tous), u)
    if meilleur is None or meilleur[0] > 14 * meilleur[3]:
        return None
    _, nom, y_p, u = meilleur
    lefts = [m[1] for _, m in nommes]
    x_l = statistics.median(lefts) if lefts else min(m[1] for m in contribs) - 72 * u
    return nom, x_l, y_p, u


def _ligne_team(mots, hauteur_image, largeur_image=None):
    """(mots Team, y de la ligne) lus sur la ligne du bas, ou None. Team 2 est à 249 unités de Team 1 ; un seul mot lu suffit."""
    c = [m for m in mots if re.fullmatch(r"(?i)team\s*[12]?|[12]\s*팀", m[0]) and m[2] > 0.55 * hauteur_image
         and (not largeur_image or not m[0].endswith("팀") or m[1] < 0.72 * largeur_image)]      # v46 : « 2팀 도전 » (bouton, à droite) écarté
    if not c and any(re.search(r"[가-힣]", m[0]) for m in mots):
        # 24/12 (DgJ9oZz6L_Y) : « 1팀 » / « 2팀 » lus « 18 » / « 28 » ; acceptés seulement suivis d'un pourcentage sur la même ligne
        c = [(m[0][0] + "팀", *m[1:]) for m in mots if m[0] in ("18", "28") and m[2] > 0.55 * hauteur_image
             and (not largeur_image or m[1] < 0.72 * largeur_image)
             and any("%" in n[0] and abs(n[2] - m[2]) < 20 and 0 < n[1] - m[1] < 120 for n in mots)]
    if not c:
        return None
    c.sort(key=lambda m: m[1])
    return c, statistics.median(m[2] for m in c)


def _un_nombre(textes, elargi=False):
    """Candidats d'une zone : les chiffres de chaque lecture (séparateurs mal lus ignorés : les contrôles (a)(c) valident) ; `elargi` :
    aussi sans 1 à 3 chiffres parasites en tête (portrait, cadre)."""
    sortie = []
    for t in textes:
        for ligne in (t or "").splitlines():
            ch = re.sub(r"\D", "", ligne)
            if not 1 <= len(ch) <= 16:
                continue
            sortie.append(int(ch))
            if elargi:
                sortie += [int(ch[c:]) for c in (1, 2, 3) if len(ch) > c + 3]
    return sortie


# --- lecture d'une image ------------------------------------------------------------------------

def lire(outils, png, texte=None):
    """`_lire`, et si rien n'est trouvé sur un écran à deux « RESULT » superposés (montage du créateur, 24/12 DgJ9oZz6L_Y : la vignette
    d'un autre essai brouille les ancres), une 2e lecture avec la zone de la vignette noircie (haut droit : le grand écran garde sa
    colonne gauche et son bloc du bas). Les contrôles (somme exacte) restent les mêmes."""
    e = _lire(outils, png, texte)
    if e or not detecter(texte):
        return e
    try:
        from PIL import Image, ImageDraw
        with Image.open(png) as im:
            img = im.convert("RGB")
        ImageDraw.Draw(img).rectangle([int(img.width * 0.345), 0, img.width, int(img.height * 0.69)], fill=0)
        with tempfile.TemporaryDirectory() as tmp:
            masque = Path(tmp) / "masque.png"
            img.save(masque)
            return _lire(outils, str(masque), texte)
    except (ImportError, OSError):
        return e


def _lire(outils, png, texte=None):
    """Valeurs de l'écran de palier : dict (None = illisible) ; {} si les libellés ne sont pas trouvés. Ne décide rien : `controles`."""
    taille = outils.dimensions(png)
    if not taille:
        return {}
    largeur_img, hauteur_img = taille
    mots = outils.boites(png)
    r = repere(mots, largeur_img, hauteur_img)
    if not r:
        try:                                   # v46 : libellés coréens (non lus par le tesseract anglais)
            mots = outils.boites(png, "kor+eng")
        except TypeError:
            return {}
        r = repere(mots, largeur_img, hauteur_img)
    if not r:
        return {}
    layout, x_l, y_p, u = r
    coreen = any(re.search(r"[가-힣]", m[0]) for m in mots)
    langues = "kor+eng" if coreen else "eng"
    dec = DECALAGES[layout]
    successeur = layout == "successeur"
    y_total, y_chasseur = y_p + dec["total"] * u, y_p + dec["hunter"] * u
    e = {"layout": layout, "echelle": round(u, 3)}
    # titre : « Tier N Team M » (le titre peut être plus à gauche que la colonne des cartes)
    tit = _lire_zone(outils, png, x_l - 160 * u, y_p - 70 * u, 660 * u, 62 * u, None, psm=7, variantes=((3, None), (3, 140)), langues=langues)
    tit.append(texte or "")
    paires = [(int(m.group(1)), int(m.group(2))) for t in tit for m in [_TITRE.search(t) or _TITRE_KO.search(sans_espaces(t))] if m]
    pal = _candidats(paires, 1)
    e["tier"], e["team"] = (pal[0] if pal else (None, None))
    # lignes de contributions : joueur, [successeur], chasseurs 1 à 3
    lignes = [("player", y_p + 40 * u)]
    if successeur:
        lignes.append(("successor", y_p + dec["successor"] * u + 40 * u))
    lignes += [(f"hunter_{k}", y_chasseur + (44 + 68.5 * (k - 1)) * u) for k in (1, 2, 3)]
    zones = {nom: (x_l + 190 * u, y - 2 * u, 198 * u, 62 * u, CHIFFRES) for nom, y in lignes}
    zones["total"] = (x_l - 4 * u, y_total + 25 * u, 385 * u, 75 * u, CHIFFRES)      # 22/12 : 345 u coupait le dernier chiffre d'un total à 14 chiffres
    lt = _ligne_team(mots, hauteur_img, largeur_img)           # bloc du bas : Rank Score, Goal Progress, Team 1 %, Team 2 %
    if lt:
        c, y_team = lt
        ko = any("팀" in m[0] for m in c)
        x1 = next((m[1] for m in c if re.search(r"1", m[0]) and (ko == ("팀" in m[0]))), None)
        x2 = next((m[1] for m in c if re.search(r"2", m[0]) and (ko == ("팀" in m[0]))), None)
        if x1 is None and x2 is not None:
            x1 = x2 - 249 * u
        if x1 is None:                       # « Team » seul : le plus à gauche est Team 1
            x1 = c[0][1]
        if x2 is None:
            x2 = x1 + 249 * u
        top = y_team - 122 * u
        if ko:        # v46 : « 1팀 » est dans la pastille, valeur plus près du libellé ; reste de la barre à droite (100 − Goal Progress)
            zones["rank_score"] = (x1 - 70 * u, top, 265 * u, 70 * u, CHIFFRES)
            zones["goal"] = (x1 + 235 * u, top, 185 * u, 70 * u, CHIFFRES_POURCENT)
            zones["t1"] = (x1 + 38 * u, y_team - 12 * u, 95 * u, 40 * u, CHIFFRES_POURCENT)
            zones["t2"] = (x2 + 38 * u, y_team - 12 * u, 95 * u, 40 * u, CHIFFRES_POURCENT)
            zones["t1b"] = (x1 + 38 * u, y_team + 2 * u, 95 * u, 44 * u, CHIFFRES_POURCENT)
            zones["t2b"] = (x2 + 38 * u, y_team + 2 * u, 95 * u, 44 * u, CHIFFRES_POURCENT)
            zones["reste"] = (x2 + 215 * u, y_team - 12 * u, 95 * u, 40 * u, CHIFFRES_POURCENT)
        else:
            zones["rank_score"] = (x1 - 50 * u, top, 265 * u, 70 * u, CHIFFRES)
            zones["goal"] = (x1 + 265 * u, top, 185 * u, 70 * u, CHIFFRES_POURCENT)
            zones["t1"] = (x1 + 82 * u, y_team - 12 * u, 95 * u, 40 * u, CHIFFRES_POURCENT)
            zones["t2"] = (x2 + 82 * u, y_team - 12 * u, 95 * u, 40 * u, CHIFFRES_POURCENT)
            # 22/12 (IgudiMPVIKc) : la boîte du mot « Team » (OCR) peut être ~15 px trop haute sur fond lumineux : la zone d'origine coupe alors
            # le bas des chiffres (« 36.21 % » lu 99,10). Zones décalées vers le bas : lectures en plus, les contrôles (a)(b) décident.
            zones["t1b"] = (x1 + 82 * u, y_team + 2 * u, 95 * u, 44 * u, CHIFFRES_POURCENT)
            zones["t2b"] = (x2 + 82 * u, y_team + 2 * u, 95 * u, 44 * u, CHIFFRES_POURCENT)
    pt = next((m for m in mots if m[0].lower() in ("time", "시간") and m[2] < 0.2 * hauteur_img), None)
    if pt:                                   # temps de jeu : à droite du mot « Time » (mm:ss, secondes < 60)
        zones["play_time"] = (pt[1] + pt[3] + 5 * u, pt[2] - 8 * u, 150 * u, 38 * u, CHIFFRES_TEMPS)
    brut = {nom: [] for nom in zones}
    gab = _lectures_gabarits(png, zones)
    for nom, textes in gab.items():       # 22/12 : même police que le Results GB -> gabarits de chiffres, votes en plus
        brut[nom] += textes
    gab_rang = [int(re.sub(r"\D", "", t)) for t in gab.get("rank_score", [])]
    noms_contrib = [n for n in zones if n in ("player", "successor", "hunter_1", "hunter_2", "hunter_3", "total")]

    def calculer(elargi):
        cand = {n: _candidats(_un_nombre(brut[n], elargi=elargi), 8) for n in noms_contrib}
        for n in noms_contrib:
            # 22/12 (IgudiMPVIKc) : les gabarits lisent les contributions en entier là où tesseract perd des chiffres de tête (5380 pour
            # 544,005,380) et la somme (c) passe quand même avec les valeurs tronquées : les valeurs des gabarits passent devant ; (c) décide toujours.
            g = [int(re.sub(r"\D", "", t)) for t in gab.get(n, []) if re.sub(r"\D", "", t)]
            cand[n] = _gabarits_devant(g, _un_nombre(brut[n], elargi=elargi), 8)
        if "rank_score" in zones:
            cand["rank_score"] = _candidats(_un_nombre(brut["rank_score"]), 8)
            # 22/12 : un Rank Score que les gabarits lisent aussi passe devant (tesseract lisait 17 261 076 pour 17 261 078, contrôle (a) à ±100 aveugle)
            cand["rank_score"] = [v for v in cand["rank_score"] if v in gab_rang] + [v for v in cand["rank_score"] if v not in gab_rang]
            for k in ("goal", "t1", "t2", "reste"):
                if k in brut:
                    autres = brut.get(k + "b", []) if k in ("t1", "t2") else []
                    g = [pourcentage(t) for n in ((k, k + "b") if k in ("t1", "t2") else (k,)) for t in gab.get(n, [])]
                    cand[k] = _gabarits_devant(g, [pourcentage(t) for t in brut[k] + autres], 4)
        horloges = []
        for t in brut.get("play_time", []):
            m = re.search(r"(\d{1,2}):(\d{2})(?!\d)", t)
            if m and int(m.group(2)) < 60:
                horloges.append(f"{int(m.group(1)):02d}:{m.group(2)}")
        e["play_time"] = (_candidats(horloges, 1) or [None])[0]
        e.update(_choisir(cand, successeur, e.get("tier")))
        e["_candidats"] = cand
        return controles(e)[0]

    # 1er étage, 2e étage (plus de prétraitements) : chiffres tels que lus ; 3e étage : sans 1 à 3 chiffres de tête (portrait, cadre),
    # jamais `sûr` (une somme fausse mais cohérente est possible : `via_expansion` fait échouer le contrôle c)
    BAS = ("rank_score", "goal")        # Rank Score et objectif : toujours tous les prétraitements (t1, t2 : par étage) (un chiffre mal lu reste cohérent : 48,79 / 48,75)
    for k, etage in enumerate((VARIANTES, VARIANTES_PLUS)):
        for nom, (x, y, w, h, extra) in zones.items():
            if nom in BAS:
                if k == 0:
                    brut[nom] += _lire_zone(outils, png, x, y, w, h, extra, variantes=VARIANTES_BAS, langues=langues)
                continue
            brut[nom] += _lire_zone(outils, png, x, y, w, h, extra, variantes=etage, langues=langues)
        if calculer(False):
            return e
    e["via_expansion"] = False
    if not calculer(True):
        e["via_expansion"] = False
        return e
    e["via_expansion"] = True            # passe les contrôles seulement grâce aux chiffres de tête écartés : écran sans score
    return e


def _choisir(cand, successeur, tier=None):
    """Combinaison de candidats qui passe le contrôle (c) (somme des contributions = total), sinon la plus votée ; Rank Score, objectif et
    équipes : combinaison qui passe (b) puis (a) (palier lu), sinon la plus votée."""
    noms = ["player"] + (["successor"] if successeur else []) + ["hunter_1", "hunter_2", "hunter_3"]
    listes = [cand.get(n) or [None] for n in noms]
    totaux = cand.get("total") or [None]
    choix = None
    for combo in product(*listes):
        if None in combo:
            continue
        for t in totaux:
            if t is not None and sum(combo) == t:
                choix = (combo, t)
                break
        if choix:
            break
    if choix is None:
        choix = (tuple(l[0] if l else None for l in listes), totaux[0] if totaux else None)
    combo, total = choix
    r = dict(zip(noms, combo))
    sortie = {"player": r["player"], "successor": r.get("successor"), "successeur_present": successeur,
              "hunters": [r["hunter_1"], r["hunter_2"], r["hunter_3"]], "total_contribution": total}
    rangs, buts, t1s, t2s = (cand.get(k) or [None] for k in ("rank_score", "goal", "t1", "t2"))
    pris = None
    for exige_a in (True, False):
        meilleurs = []
        for rk, g, a, b in product(rangs, buts, t1s, t2s):
            if None in (rk, g, a, b) or abs(g - (a + b)) > TOLERANCE_POURCENT + 1e-9:
                continue
            ecart_a = abs(rk - 1_000_000 * (tier - 1 + g / 100)) if tier is not None else None
            if exige_a and (ecart_a is None or ecart_a > TOLERANCE_RANK):
                continue
            # 22/12 : (a) valide à ±100 près, donc l'écart à la formule ne départage pas deux lectures de Rank Score (17 261 076 / 17 261 078) :
            # on prend l'ordre des candidats (gabarits puis votes) ; sans (a) exigé (palier non lu), écart à la formule comme avant
            meilleurs.append((round(abs(g - (a + b)), 4), rangs.index(rk) if exige_a else (ecart_a if ecart_a is not None else 0), (rk, g, a, b)))
        if meilleurs:
            pris = min(meilleurs, key=lambda m: m[:2])[2]       # lecture la plus cohérente d'abord (écart (b), puis (a))
            break
    if pris is None:
        pris = (rangs[0], buts[0], t1s[0], t2s[0])
    sortie["rank_score"], sortie["goal_progress"], sortie["team_pct"] = pris[0], pris[1], [pris[2], pris[3]]
    restes = cand.get("reste")
    if restes:       # v46 : reste de la barre (coréen) : la lecture la plus proche de 100 − Goal Progress
        sortie["reste"] = min(restes, key=lambda r: abs(r + pris[1] - 100)) if pris[1] is not None else restes[0]
    return sortie


NOTE_GOAL_RECALCULE = "Goal Progress recalculé sur les équipes"


def recalculer_goal(e):
    """v47 : Goal Progress illisible ou ≠ Team 1 % + Team 2 % (l'OCR perd souvent le chiffre de tête : « 57,51 » lu « 7,91 »), les deux
    pourcentages d'équipe étant lus : Goal Progress = Team 1 % + Team 2 %, à condition que (a) soit juste avec cette valeur (± TOLERANCE_RANK)
    et que (c) soit juste (et (d) si le reste est lu). Retourne (écran, note) : l'écran est une copie corrigée + `NOTE_GOAL_RECALCULE`,
    ou (e, None) sans changement. Le vote ≥ 2 images s'applique ensuite comme pour toute lecture."""
    pct = e.get("team_pct") or [None, None]
    goal, tier, rank = e.get("goal_progress"), e.get("tier"), e.get("rank_score")
    if None in pct or tier is None or rank is None:
        return e, None
    somme = round(pct[0] + pct[1], 2)
    if goal is not None and abs(goal - somme) <= TOLERANCE_POURCENT + 1e-9:
        return e, None
    if abs(rank - 1_000_000 * (tier - 1 + somme / 100)) > TOLERANCE_RANK:
        return e, None
    essai = {**e, "goal_progress": somme}
    if [n for n in controles(essai)[1] if n.startswith(NOTE_PREFIXE + "c") or n.startswith(NOTE_PREFIXE + "d")]:
        return e, None
    return essai, NOTE_GOAL_RECALCULE


# --- contrôles (SPEC v40 §3) -----------------------------------------------------------------------

def controles(e):
    """(ok, notes) : (a) |Rank Score − 1e6 × (Tier − 1 + Goal % / 100)| ≤ 100 ; (b) |Goal % − (Team 1 % + Team 2 %)| ≤ 0,05 ;
    (c) Player + Successor + Hunter 1 + 2 + 3 = Total Contribution. Une valeur illisible fait échouer le contrôle concerné."""
    notes = []
    tier, rank, goal, pct = e.get("tier"), e.get("rank_score"), e.get("goal_progress"), e.get("team_pct") or [None, None]
    if None in (tier, rank, goal):
        notes.append(NOTE_PREFIXE + "a : palier, Rank Score ou Goal Progress illisible")
    else:
        attendu = 1_000_000 * (tier - 1 + goal / 100)
        if abs(rank - attendu) > TOLERANCE_RANK:
            notes.append(NOTE_PREFIXE + f"a : Rank Score {rank} ≠ {int(round(attendu))} (palier {tier}, {goal} %)")
    if None in (goal, *pct):
        notes.append(NOTE_PREFIXE + "b : Goal Progress ou pourcentage d'équipe illisible")
    elif abs(goal - (pct[0] + pct[1])) > TOLERANCE_POURCENT + 1e-9:
        notes.append(NOTE_PREFIXE + f"b : Goal Progress {goal} % ≠ Team 1 {pct[0]} % + Team 2 {pct[1]} %")
    parts = [e.get("player"), *( [e.get("successor")] if e.get("successeur_present") else [] ), *(e.get("hunters") or [None, None, None])]
    total = e.get("total_contribution")
    if total is None or None in parts or len(parts) < 4:
        notes.append(NOTE_PREFIXE + "c : contribution illisible")
    elif sum(parts) != total:
        notes.append(NOTE_PREFIXE + f"c : somme {sum(parts)} ≠ Total Contribution {total}")
    reste = e.get("reste")
    if reste is not None and goal is not None and abs(reste + goal - 100) > TOLERANCE_POURCENT + 1e-9:       # (d) v46, si le reste de la barre est lu
        notes.append(NOTE_PREFIXE + f"d : reste {reste} % + Goal Progress {goal} % ≠ 100 %")
    if e.get("via_expansion"):
        notes.append(NOTE_PREFIXE + "c : chiffres de tête écartés pour passer le contrôle (lecture non fiable)")
    if e.get("team") not in (1, 2):
        notes.append(NOTE_PREFIXE + "équipe illisible")
    return not notes, notes


# --- texte (titre, description, sous-titres) : SPEC v40 §4 ------------------------------------------------

_PALIER_MOTS = r"(?:tier|round|palier|단계|\bt)"
_CLEAR = re.compile(rf"(?:{_PALIER_MOTS}\s*[-:#]?\s*(\d{{1,2}})\s*(?:clear(?:ed)?|terminé|완료|クリア)|clear(?:ed)?\s*(?:the\s*)?{_PALIER_MOTS}\s*[-:#]?\s*(\d{{1,2}}))", re.IGNORECASE)
_PALIER = re.compile(rf"(?<![a-z0-9]){_PALIER_MOTS}\s*[-:#]?\s*(\d{{1,2}})(?!\d)", re.IGNORECASE)
_PALIER_SUFFIXE = re.compile(r"(?<![a-z0-9])(\d{1,2})\s*(?:R|라운드|단계)(?![a-z0-9])", re.IGNORECASE)
_RANK_TEXTE = re.compile(r"rank\s*score\D{0,12}(\d{1,3}(?:[.,]\d{3}){2}|\d{7,8})(?!\d)", re.IGNORECASE)
# v43 : intervalle (« Tier 1–5 », « T1-T5 », « tier 1 to 5 » : le plus grand), palier + pourcentage (« Tier 17 100% », « Round 17 (100%) », « TIER 17 POC 100% »)
_INTERVALLE = re.compile(rf"(?<![a-z0-9]){_PALIER_MOTS}\s*[-:#]?\s*(\d{{1,2}})\s*(?:[-–—~]|to|à)\s*(?:{_PALIER_MOTS}\s*[-:#]?\s*)?(\d{{1,2}})(?!\d)", re.IGNORECASE)
_PALIER_POURCENT = re.compile(rf"(?<![a-z0-9]){_PALIER_MOTS}\s*[-:#]?\s*(\d{{1,2}})(?!\d)[^\d%]{{0,14}}?(\d{{1,3}}(?:[.,]\d+)?)\s*%", re.IGNORECASE)
# « 19R 35.4% » / « 19라운드 35.4퍼» = palier 19 à 35,4 % (28/11, Alexis ; Pj6QzXQ81jQ)
_RONDE_POURCENT = re.compile(r"(?<![a-z0-9])(\d{1,2})\s*(?:R|라운드|단계)(?![a-z0-9])[^\d%]{0,14}?(\d{1,3}(?:[.,]\d+)?)\s*(?:%|퍼센트|퍼)", re.IGNORECASE)
MARQUES_POC = ("power of calamity", "calamity", "calamidad", "puissance de la calamité", "calamité")
_MARQUE_POC = re.compile(r"(?<![a-z0-9])poc(?![a-z0-9])|권좌|" + "|".join(re.escape(m) for m in MARQUES_POC), re.IGNORECASE)
_MARQUE_AUTRE = re.compile(r"unstable dungeon|(?<![a-z])instance(?![a-z])|(?<![a-z])encore(?![a-z])|simulation gate|battlefield|guild boss|"
                           r"hall of (?:the )?monarchs|workshop of brilliant light|(?<![a-z])wobl(?![a-z])", re.IGNORECASE)      # v46.1 : WOBL, mode non suivi
NOTE_PALIER_POURCENT = "palier et % du titre"
NOTE_PALIER_TITRE = "palier du titre : rang prudent"
NOTE_PALIER_CLEAR = "palier du titre : clear"
NOTE_DEGATS_INFO = "dégâts du texte : information"
UNITE_RANK_SCORE = 1_000_000


def lecture_texte(meta, textes, config, lecture_vide, notes_reset=()):
    """POC refonte : lecture provisoire (`a_verifier`, `exact: false`) d'après le texte, ou None. Ordre : `Rank Score` écrit (7-8 chiffres) >
    « Tier N clear » (N × 1e6) > « Tier N » / « T N » / « palier N » / « 단계 N » (borne basse (N − 1) × 1e6, la plus haute des mentions,
    note « palier du titre : rang prudent »). Un nombre de dégâts n'est plus un score : note « dégâts du texte : information » seulement
    (jamais seul : sans palier ni Rank Score, aucune lecture). [À VÉRIFIER : mots coréen et japonais]"""
    from scores import extraire
    info = False
    zero = None
    for source, texte in textes:
        t = texte or ""
        if config.get("plausible", {}).get("poc") and extraire(t, "poc", config, source) not in (None, False, {}, []):
            info = True
        trouve = None
        m = _RANK_TEXTE.search(t)
        if m:
            v = int(re.sub(r"[.,]", "", m.group(1)))
            if 1_000_000 <= v < 100_000_000:
                trouve = (v, "rank_score", f"Rank Score du texte : {m.group(1)}", None)
        # v43 : Tier / T / palier / Round / 단계 ne donnent un score POC que si le même texte porte une marque POC et aucune marque d'un autre mode
        if trouve is None and _MARQUE_POC.search(t) and not _MARQUE_AUTRE.search(t):
            n = [int(a or b) for a, b in _CLEAR.findall(t)]
            if n:
                trouve = (max(n) * UNITE_RANK_SCORE, "clear", NOTE_PALIER_CLEAR, max(n))
            if trouve is None:
                paliers = [int(x) for x in _PALIER.findall(t) if 1 <= int(x) <= 99]
                paliers += [int(x) for x in _PALIER_SUFFIXE.findall(t) if 1 <= int(x) <= 99]
                paliers += [int(b) for _a, b in _INTERVALLE.findall(t) if 1 <= int(b) <= 99 and int(b) > int(_a)]
                candidats = [((p - 1) * UNITE_RANK_SCORE, NOTE_PALIER_TITRE, p) for p in paliers]
                for a, pct in _PALIER_POURCENT.findall(t):
                    p, pc_ = int(a), float(pct.replace(",", "."))
                    if 1 <= p <= 99 and 0 < pc_ <= 100:
                        candidats.append((round(UNITE_RANK_SCORE * (p - 1 + pc_ / 100)), NOTE_PALIER_POURCENT, p))
                for a, pct in _RONDE_POURCENT.findall(t):
                    p, pc_ = int(a), float(pct.replace(",", "."))
                    if 1 <= p <= 99 and 0 < pc_ <= 100:
                        candidats.append((round(UNITE_RANK_SCORE * (p - 1 + pc_ / 100)), NOTE_PALIER_POURCENT, p))
                if candidats:
                    v, note, p = max(candidats, key=lambda c: c[0])
                    trouve = (v, "palier", note, p)
        if trouve:
            lec = lecture_vide(meta, "poc")
            lec["notes"] += list(notes_reset)
            lec.update(score=trouve[0], score_source=source, regles=config.get("tri1_version"), exact=False, confidence="a_verifier",
                       detail={"poc_texte": trouve[1], "palier": trouve[3]})
            lec["notes"].append(trouve[2])
            if info:
                lec["notes"].append(NOTE_DEGATS_INFO)
            if trouve[0] > 0:
                return lec
            zero = zero or lec         # v43 : borne basse 0 = jamais un score : une autre source peut mieux dire ; gardée seulement si rien d'autre
    return zero


def semaine_refonte(meta, config):
    """Vrai si la vidéo (date de publication) appartient à une semaine de la refonte du POC (`poc_refonte.semaine_debut`)."""
    from semaine import semaine_de
    debut = ((config or {}).get("poc_refonte") or {}).get("semaine_debut")
    return bool(debut and meta.get("published_at") and semaine_de(meta["published_at"]) >= debut)
