"""Relevé automatique de l'ordre des compétences d'une run (SPEC_ROTATION.md v1, discussion 3).

Passage PC, après les tris 3-4, sur la vidéo DÉJÀ téléchargée : images à 10/s entre les bornes de la run (720p), états des boutons
(« prêt » -> « en recharge »), jauge de noyau, portrait actif (tag), fusion des doublons < 0,5 s, confiance par les recharges de la base.
Sortie : `data/rotations/<semaine>/<mode>/<video_id>.json` + `_rapport.md`. Aucune image complète n'est gardée (SPEC §2.7) : seulement
des recadrages dans `data/rotations/<semaine>/<mode>/_crops/`.

Les zones du HUD (`config/rotation.json`, `zones`) sont `null` tant que le HUD n'a pas été calibré [À CALIBRER] sur wJ9CwjKwyco : le fichier
porte alors `limites: ["hud-non-trouve"]`, aucun événement n'est inventé, et quelques recadrages de grandes zones du HUD sont gardés pour
la calibration. Les fonctions de détection sont pures (images PIL + zones en fractions `[x0, y0, x1, y1]`) et testées sur des images synthétiques."""
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
CONFIG = RACINE / "pipeline" / "config" / "rotation.json"
SLOTS = ("skill_1", "skill_2", "ultimate", "core", "tag", "sjw_skill_1", "sjw_skill_2", "sjw_ultimate", "sjw_qte")
BOUTONS_HUNTER = ("skill_1", "skill_2", "ultimate")
BOUTONS_SJW = ("sjw_skill_1", "sjw_skill_2", "sjw_ultimate", "sjw_qte")
TYPE_BASE = {"skill_1": "skill_1", "skill_2": "skill_2", "ultimate": "ultimate"}      # `type` des compétences dans `hunters.json`


def charger_config(chemin=CONFIG):
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


# --- mesures sur les images ---------------------------------------------------------------------------------------------

def _np():
    import numpy as np
    return np


def recadrer(image, zone):
    w, h = image.size
    return image.crop((round(zone[0] * w), round(zone[1] * h), round(zone[2] * w), round(zone[3] * h)))


def luminance(image, zone):
    """Luminance moyenne (0-255) de la zone."""
    np = _np()
    return float(np.asarray(recadrer(image, zone).convert("L"), dtype=float).mean())


def remplissage(image, zone, seuil=128):
    """Part (0-1) des pixels de la zone plus clairs que `seuil` : jauge de noyau pleine / vide."""
    np = _np()
    a = np.asarray(recadrer(image, zone).convert("L"), dtype=float)
    return float((a >= seuil).mean())


def vignette(image, zone, taille=16, masque=None):
    """Vignette `taille` × `taille` (gris) de la zone. `masque` = [x0, y0, x1, y1] (fractions de la zone) : ces cellules valent NaN (v2.1 : chiffre de
    recharge du changement de personnage, masqué dans la comparaison des portraits ; les comparaisons utilisent nanmean)."""
    np = _np()
    v = np.asarray(recadrer(image, zone).convert("L").resize((taille, taille)), dtype=float)
    if masque:
        x0, y0, x1, y1 = masque
        v[int(y0 * taille):int(-(-y1 * taille // 1)), int(x0 * taille):int(-(-x1 * taille // 1))] = float("nan")
    return v


def format_16_9(taille, tolerance=0.02):
    return bool(taille) and taille[1] > 0 and abs(taille[0] / taille[1] - 16 / 9) <= tolerance


# --- détection -----------------------------------------------------------------------------------------------------------

def etats_bouton(serie, cfg):
    """`serie` = [(t, luminance)] d'un bouton -> [(t, "pret" | "recharge")]. Référence = 90e centile de la série (bouton prêt) ; « en
    recharge » sous `pret_ratio` × référence. Un bouton dont la luminance ne varie pas (écart < `variation_min`) est toujours prêt."""
    np = _np()
    if not serie:
        return []
    valeurs = np.array([v for _, v in serie])
    ref = float(np.percentile(valeurs, 90))
    if ref <= 0 or (valeurs.max() - valeurs.min()) / max(ref, 1e-9) < cfg.get("variation_min", 0.2):
        return [(t, "pret") for t, _ in serie]
    seuil = cfg.get("pret_ratio", 0.6) * ref
    return [(t, "pret" if v >= seuil else "recharge") for t, v in serie]


def transitions_recharge(etats, confirmation=2):
    """Temps (1re image en recharge) des passages « prêt » -> « en recharge », confirmés sur `confirmation` images de suite."""
    sortie, prec = [], "pret"
    for i, (t, e) in enumerate(etats):
        if prec == "pret" and e == "recharge" and all(x[1] == "recharge" for x in etats[i:i + confirmation]) and len(etats[i:i + confirmation]) == confirmation:
            sortie.append(t)
        prec = e
    return sortie


def transitions_jauge(serie, cfg):
    """`serie` = [(t, remplissage)] : instants où la jauge de noyau se vide (pleine -> vide en moins de `jauge_duree_s`)."""
    haut, bas, duree = cfg.get("jauge_pleine", 0.6), cfg.get("jauge_vide", 0.2), cfg.get("jauge_duree_s", 0.3)
    sortie, dernier_haut = [], None
    for t, v in serie:
        if v >= haut:
            dernier_haut = t
        elif v <= bas and dernier_haut is not None and t - dernier_haut <= duree + 1e-9:
            sortie.append(t)
            dernier_haut = None
        elif v <= bas:
            dernier_haut = None
    return sortie


def changements_portrait(vignettes, cfg):
    """`vignettes` = [(t, tableau)] du portrait actif -> temps où il change (écart moyen entre deux images > `portrait_diff`) ; un changement
    n'est compté qu'une fois par `fusion_s`."""
    np = _np()
    sortie, prec, dernier = [], None, -1e9
    for t, v in vignettes:
        if prec is not None and float(np.nanmean(np.abs(v - prec))) > cfg.get("portrait_diff", 25) and t - dernier >= cfg.get("fusion_s", 0.5):
            sortie.append(t)
            dernier = t
        prec = v
    return sortie


# --- détection par le chiffre de recharge (v3) --------------------------------------------------------------------------

def hud_present(vignettes, seuil=0.4):
    """`vignettes` = [(t, tableau)] d'un bouton qui ne change jamais (esquive, zone `ancre`) -> {t: bool} : le HUD est affiché quand la vignette
    ressemble (corrélation ≥ `seuil`) à la vignette médiane de la série (le HUD est affiché la plupart du temps). Cinématiques d'ultime,
    écrans noirs et Results : faux. Mesuré sur wJ9CwjKwyco : HUD ≥ 0,85 (≥ 0,5 si le bouton porte un chiffre), sans HUD ≤ 0,23."""
    np = _np()
    if not vignettes:
        return {}
    mediane = np.median(np.array([v.ravel() for _, v in vignettes]), axis=0)

    def corr(a, b):
        a, b = a - a.mean(), b - b.mean()
        d = float(np.linalg.norm(a) * np.linalg.norm(b))
        return float(a @ b) / d if d > 0 else 0.0
    return {t: corr(v.ravel(), mediane) >= seuil for t, v in vignettes}


def etats_par_chiffres(lectures, pret_min=2):
    """`lectures` = [(t, valeur | None | "hors")] d'un bouton (valeur = chiffre de recharge lu, None = aucun chiffre, "hors" = HUD absent) ->
    [(t, "pret" | "recharge")] sans les images « hors ». Un « prêt » isolé (moins de `pret_min` images sans chiffre de suite) dans une recharge
    est un chiffre mal lu : il reste « recharge »."""
    lues = [(t, v) for t, v in lectures if v != "hors"]
    etats = [(t, "pret" if v is None else "recharge") for t, v in lues]
    i = 0
    while i < len(etats):
        if etats[i][1] == "pret":
            j = i
            while j < len(etats) and etats[j][1] == "pret":
                j += 1
            if 0 < i and j < len(etats) and j - i < pret_min:
                etats[i:j] = [(t, "recharge") for t, _ in etats[i:j]]
            i = j
        else:
            i += 1
    return etats


def lecture_chiffres(frames, zone, ocr, presents, pas_s=0.5, maxi=99):
    """Une lecture du chiffre de recharge toutes les `pas_s` s : [(t, valeur | None | "hors")]. Valeur hors 0-`maxi` = None."""
    sortie, dernier = [], None
    for t, im in frames:
        if dernier is not None and t - dernier < pas_s - 1e-6:
            continue
        dernier = t
        if presents and not presents.get(t, True):
            sortie.append((t, "hors"))
            continue
        v = lire_recharge(ocr(recadrer(im, zone)))
        sortie.append((t, v if v is not None and 0 <= v <= maxi else None))
    return sortie


def lectures_ocr(recadrages, boutons, ocr, presents, brut=None):
    """`recadrages` = [(t, {zone: image PIL recadrée})] (1080p, toutes les `ocr_pas_s` s) -> {bouton: [(t, valeur | None | "hors")]}. `brut` (liste,
    optionnelle) reçoit (bouton, t, texte OCR) pour la calibration."""
    sortie = {b: [] for b in boutons}
    for t, zs in recadrages:
        for b in boutons:
            if presents and not presents.get(t, True):
                sortie[b].append((t, "hors"))
                continue
            texte = ocr(zs[b])
            if brut is not None:
                brut.append((b, t, texte))
            v = lire_recharge(texte)
            sortie[b].append((t, v if v is not None and 0 <= v <= 99 else None))
    return sortie


def purger_constantes(lectures, maxi=4):
    """Un chiffre identique sur plus de `maxi` (4 : 4 lectures par chiffre en ralenti 0,5x vu sur a-923ClD9Rc) lectures de suite n'est pas un compte à rebours (il change chaque seconde) mais une partie de l'icône
    lue comme un chiffre (wJ9CwjKwyco : l'icône de E lue « 4 » sur 20 s de suite) : ces lectures deviennent None. Les lectures vides (None) et
    les images sans HUD entre deux lectures identiques ne coupent pas la suite (E lue « 14 » 6 fois en 3,5 s avec des trous : v6)."""
    sortie = list(lectures)
    vus = [i for i, (_, v) in enumerate(sortie) if v not in (None, "hors")]
    k = 0
    while k < len(vus):
        m = k
        while m < len(vus) and sortie[vus[m]][1] == sortie[vus[k]][1]:
            m += 1
        if m - k > maxi:
            for i in vus[k:m]:
                sortie[i] = (sortie[i][0], None)
        k = max(m, k + 1)
    return sortie


def _suite_de_recharge(lectures, t, lu, base=None, marge_s=2.0):
    """Vrai si la recharge qui commence en `t` (chiffre `lu`) n'est que la suite de la précédente : chiffres manqués par l'OCR pendant
    quelques secondes, le compteur est plus bas qu'avant et le temps affiché écoulé (images sans HUD exclues : le chrono de jeu s'arrête)
    ne dépasse pas ce qu'il restait (+ 1,5 s)."""
    if lu is None:
        return False
    avant = [(i, v) for i, (tt, v) in enumerate(lectures) if tt < t and v not in (None, "hors")]
    if not avant:
        return False
    i0, v0 = avant[-1]
    i1 = next(i for i, (tt, _) in enumerate(lectures) if tt >= t)
    pas = (lectures[1][0] - lectures[0][0]) if len(lectures) > 1 else 0.5
    ecoule = sum(1 for _, v in lectures[i0 + 1:i1] if v != "hors") * pas
    if base:                   # v2.2 (recharge de base connue) : le compteur affichait encore v0 s à t0, aucun lancement avant t0 + v0 − marge_s (2 s : réductions de recharge, ex. Phantom Slash) ; un chiffre plus haut lu entre-temps = erreur d'OCR (« 36 » pour « 06 », a-923ClD9Rc)
        hors = sum(1 for _, v in lectures[i0 + 1:i1] if v == "hors") * pas
        if (t - lectures[i0][0]) - hors < v0 - marge_s:
            return True
    return lu < v0 and ecoule <= v0 + 1.5


def transitions_chiffres(lectures, confirmation=2, ratio_relance=0.6, base_a=None, compte=None, marge_s=2.0):
    """Instants (1re image avec chiffre) où un bouton passe de « prêt » à « en recharge », avec la recharge lue (médiane des 3 premières lectures de
    la recharge : un chiffre mal lu au début ne la fausse pas). Un bouton déjà en recharge à la 1re image n'a pas d'instant de lancement connu :
    aucun événement. v2.1 : `base_a(t)` = recharge de base du bouton (s) ou None ; une 1re lecture < `ratio_relance` × base = recharge déjà en cours,
    aucun événement ; `compte` (liste) reçoit les instants de ces recharges entamées. -> [(t, valeur)]"""
    lectures = purger_constantes(lectures)
    etats = etats_par_chiffres(lectures)
    val = [(t, v) for t, v in lectures if v not in (None, "hors")]
    if not etats:
        return []
    sortie, prec = [], etats[0][1]
    for i, (t, e) in enumerate(etats):
        if i and prec == "pret" and e == "recharge" and all(x[1] == "recharge" for x in etats[i:i + confirmation]) and len(etats[i:i + confirmation]) == confirmation:
            premiers = [v for tt, v in val if tt >= t][:3]
            # v6 : le chiffre le plus haut des 3 premières lectures (un chiffre de tête perdu : « 15 » lu « 4 » ; au-delà de 60 = faux)
            plausibles = [v for v in premiers if v <= 60]
            lu = max(plausibles) if plausibles else None
            haut = max([v for tt, v in val if tt < t and v <= 60] or [0])
            base = base_a(t) if base_a else None
            if lu is not None and ((haut and lu < ratio_relance * haut) or (base and lu < ratio_relance * base)):
                if compte is not None:          # recharge déjà entamée (lancement manqué pendant une coupure) : pas un lancement
                    compte.append(t)
                prec = e
                continue
            if not _suite_de_recharge(lectures, t, lu, base, marge_s):
                sortie.append((t, lu))
        prec = e
    return sortie


def fusionner_doublons(evenements, ecart=0.5):
    """Deux détections du MÊME bouton (`slot`) à moins de `ecart` s = un seul événement (le plus tôt)."""
    gardes, dernier = [], {}
    for e in sorted(evenements, key=lambda e: e["t"]):
        if e["slot"] in dernier and e["t"] - dernier[e["slot"]] < ecart:
            continue
        dernier[e["slot"]] = e["t"]
        gardes.append(e)
    return gardes


def lire_recharge(texte):
    """Chiffre de recharge lu par l'OCR (`7.3`, `12`, `0:08`) -> secondes, ou None."""
    import re
    m = re.search(r"(\d{1,2})[.,](\d)\b", texte or "") or re.search(r"\b(\d{1,3})\b", texte or "")
    if not m:
        return None
    return float(f"{m.group(1)}.{m.group(2)}") if m.lastindex == 2 else float(m.group(1))


def preparer_chiffre(image, seuil=170, boite=(0.12, 0.22, 0.88, 0.78), hauteur=90):
    """Chiffre de recharge d'un bouton -> image noir sur blanc pour tesseract : centre de l'hexagone, min(R, V, B) (les chiffres sont blancs)
    agrandi à `hauteur` px (bicubique) puis seuillé à `seuil`, marge blanche. Essai tesseract 5 sur des chiffres 0-18, 60 (police grasse 16 px) :
    hauteur 90 + psm 7 = 15/15 lus ; 60 ou 40 px, psm 8 ou 13 : des chiffres manqués. L'image entière en gris ne lisait presque rien."""
    import numpy as np
    from PIL import Image, ImageOps
    w, h = image.size
    c = image.convert("RGB").crop((round(boite[0] * w), round(boite[1] * h), round(boite[2] * w), round(boite[3] * h)))
    g = Image.fromarray(np.asarray(c).astype(int).min(axis=2).astype("uint8"))
    g = g.resize((max(1, round(g.width * hauteur / max(1, g.height))), hauteur), Image.BICUBIC)
    return ImageOps.expand(Image.fromarray(np.where(np.asarray(g) >= seuil, 0, 255).astype("uint8")), border=30, fill=255)


def ocr_recharge(outils, tmp, seuil=170):
    """`ocr(image PIL) -> texte` pour `releves_run` : chiffre de recharge d'un bouton (`preparer_chiffre`, tesseract, chiffres seulement, un mot).
    `outils.ocr` = `pc.Outils.ocr`. Ne lève jamais : texte vide si l'OCR échoue (cooldown_read reste null)."""
    from pathlib import Path
    compteur = [0]

    def ocr(image):
        try:
            compteur[0] += 1
            png = Path(tmp) / f"_recharge_{compteur[0]}.png"
            preparer_chiffre(image, seuil).save(png)
            try:
                return outils.ocr(png, langues="eng", psm=7, timeout=30, extra=["-c", "tessedit_char_whitelist=0123456789."])
            finally:
                png.unlink(missing_ok=True)
        except Exception:
            return ""
    return ocr


# --- identité et confiance -----------------------------------------------------------------------------------------------

def recharge_base(db, hunter, slot, skill_id=None):
    """Recharge (s) de la base : `sjw_skills.json` pour les boutons de SJW (par `skill_id`), `hunters.json` pour un chasseur identifié ; None sinon."""
    if slot.startswith("sjw_"):
        return ((db.get("sjw_skills") or {}).get(skill_id) or {}).get("cooldown") if skill_id else None
    h = (db.get("hunters") or {}).get(hunter)
    for s in (h or {}).get("skills") or []:
        if s.get("type") == TYPE_BASE.get(slot):
            return s.get("cooldown")
    return None


def evaluer_confiance(evenements, db, tolerance=1.0):
    """SPEC §2.5 : `sur` si `cooldown_read` = recharge de la base ± `tolerance` s, ou si le perso est identifié, la recharge connue et l'ordre la
    respecte (même bouton jamais relancé avant la fin de la recharge) ; sinon `a_verifier` (les recharges réduites par des effets : jamais une erreur
    de lecture en soi). Modifie et retourne les événements."""
    derniers = {}
    for e in sorted(evenements, key=lambda e: e["t"]):
        base = recharge_base(db, e["hunter"], e["slot"], e.get("skill_id"))
        cle = (e["hunter"], e["slot"])
        respecte = base is None or cle not in derniers or e["t"] - derniers[cle] >= base - tolerance
        if e["slot"] in ("core", "tag") or base is None:
            e["confidence"] = "a_verifier"
        elif e.get("cooldown_read") is not None:
            e["confidence"] = "sur" if abs(e["cooldown_read"] - base) <= tolerance else "a_verifier"
        else:
            e["confidence"] = "sur" if e["hunter"] not in ("inconnu", None) and respecte else "a_verifier"
        if not respecte:
            e["confidence"] = "a_verifier"
        derniers[cle] = e["t"]
    return evenements


def identifier_portrait(image, cartes, cfg):
    """Id du chasseur dont la carte de référence (`portraits.correspondances`, SIFT) correspond au portrait ; `inconnu` sans carte ou ambiguïté."""
    if not cartes:
        return "inconnu"
    import portraits as P
    notes = P.meilleures_correspondances(image, cartes)
    ordre = sorted(notes, key=lambda k: -notes[k])
    meilleur, second = notes[ordre[0]], (notes[ordre[1]] if len(ordre) > 1 else 0)
    mini = (cfg.get("portraits") or {}).get("min_corr", 25)
    return ordre[0] if meilleur >= mini and meilleur >= 2 * max(second, 1) else "inconnu"


# --- une run -------------------------------------------------------------------------------------------------------------

def releves_run(frames, zones, cfg, db=None, cartes=None, skills_sjw=None, ocr=None, t_debut=0.0, lectures=None):
    """`frames` = [(t, image PIL)] entre les bornes ; `zones` = {bouton: [x0,y0,x1,y1], "core": …, "portrait": …, "qte": …}. Retourne la liste des
    événements (sans `t_run` : ajouté par `construire_run`) et les limites. `skills_sjw` = {bouton SJW: skill_id} (build). `ocr(image) -> texte`
    optionnel pour `cooldown_read`."""
    db, evenements, limites = db or {}, [], []
    if not frames:
        return [], ["bornes-incertaines"]
    presents = {}
    if zones.get("ancre"):
        presents = hud_present([(t, vignette(im, zones["ancre"])) for t, im in frames], cfg.get("ancre_corr", 0.4))
    # portrait actif : segments (début, id)
    actif = [(frames[0][0], "inconnu")]
    if zones.get("portrait"):
        vign = [(t, vignette(im, zones["portrait"], masque=cfg.get("portrait_masque"))) for t, im in frames if presents.get(t, True)]
        coupes = [frames[0][0]] + changements_portrait(vign, cfg)
        par_t = dict(frames)
        actif = [(t, identifier_portrait(recadrer(par_t[t], zones["portrait"]), cartes, cfg)) for t in coupes]
        for t, ident in actif[1:]:
            banniere = bool(zones.get("qte")) and luminance(par_t[t], zones["qte"]) >= cfg.get("qte_luminance", 150)
            evenements.append({"t": t, "hunter": ident, "slot": "tag", "skill_id": None, "trigger": "qte" if banniere else "inconnu",
                               "cooldown_read": None, "source": "portrait"})
    else:
        limites.append("chasseurs-inconnus")

    def hunter_a(t):
        courant = actif[0][1]
        for t0, ident in actif:
            if t0 <= t:
                courant = ident
        return courant

    par_t = dict(frames)
    entamees = []
    releves_run.recharges_entamees = 0

    def base_de(bouton, t):
        """Recharge de base du bouton à l'instant t (base de données ; SJW sans compétence connue : `recharge_base_defaut`, ex. ultime 60 s)."""
        if bouton.startswith("sjw_"):
            return recharge_base(db, "sjw", bouton, (skills_sjw or {}).get(bouton)) or (cfg.get("recharge_base_defaut") or {}).get(bouton)
        return recharge_base(db, hunter_a(t), bouton)

    par_chiffres = cfg.get("detection") == "ocr" and ocr is not None
    for bouton in BOUTONS_HUNTER + BOUTONS_SJW:
        if not zones.get(bouton):
            continue
        sjw = bouton.startswith("sjw_")
        if lectures is not None or par_chiffres:
            lect = lectures.get(bouton, []) if lectures is not None else lecture_chiffres(frames, zones[bouton], ocr, presents, cfg.get("ocr_pas_s", 0.5))
            cap = None if sjw else cfg.get("recharge_max_chasseur_s", 26)   # v6 : recharge de chasseur max 25 s dans la base (hunters.json) ; au-delà = chiffre mal lu
            for t, lu in transitions_chiffres(lect, base_a=lambda t, b=bouton: base_de(b, t), compte=entamees, marge_s=cfg.get("recharge_marge_s", 2.0)):
                if cap and lu is not None and lu > cap:
                    continue
                evenements.append({"t": t, "hunter": "sjw" if sjw else hunter_a(t), "slot": bouton,
                                   "skill_id": (skills_sjw or {}).get(bouton) if sjw else None, "trigger": None, "cooldown_read": lu, "source": "hud-recharge"})
            continue
        serie = [(t, luminance(im, zones[bouton])) for t, im in frames]
        for t in transitions_recharge(etats_bouton(serie, cfg)):
            lu = None
            if ocr:
                i = next((k for k, (tt, _) in enumerate(frames) if tt == t), None)
                lu = lire_recharge(ocr(recadrer(frames[min(i + 1, len(frames) - 1)][1], zones[bouton]))) if i is not None else None
            evenements.append({"t": t, "hunter": "sjw" if sjw else hunter_a(t), "slot": bouton,
                               "skill_id": (skills_sjw or {}).get(bouton) if sjw else None, "trigger": None, "cooldown_read": lu, "source": "hud-recharge"})
    if zones.get("core"):
        serie = [(t, remplissage(im, zones["core"], cfg.get("jauge_seuil_pixel", 128))) for t, im in frames]
        for t in transitions_jauge(serie, cfg):
            evenements.append({"t": t, "hunter": hunter_a(t), "slot": "core", "skill_id": None, "trigger": None, "cooldown_read": None, "source": "jauge"})
    releves_run.recharges_entamees = len(entamees)
    evenements = fusionner_doublons(evenements, cfg.get("fusion_s", 0.5))
    if any(e["hunter"] == "inconnu" for e in evenements if e["slot"] in BOUTONS_HUNTER + ("core", "tag")) and "chasseurs-inconnus" not in limites:
        limites.append("chasseurs-inconnus")
    return evaluer_confiance(evenements, db, cfg.get("tolerance_recharge_s", 1.0)), limites


def lire_chrono(texte):
    """Chrono du combat lu par l'OCR -> secondes (float) ou None. Formats `mm:ss.mmm`, `ss.mmm` (jamais d'entier seul : trop de faux positifs)."""
    import re
    t = (texte or "").replace(",", ".").replace(";", ":").strip()
    m = re.search(r"(\d{1,2}):(\d{2})\.(\d{1,3})", t)
    if m:
        return round(int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3).ljust(3, "0")) / 1000, 3)
    m = re.search(r"(?<!\d)(\d{1,2})\.(\d{3})(?!\d)", t)
    return round(int(m.group(1)) + int(m.group(2)) / 1000, 3) if m else None


def preparer_chrono(image, seuil=170, hauteur=60):
    """Zone du chrono -> noir sur blanc pour tesseract (chiffres blancs : min(R, V, B), seuil, agrandi à `hauteur` px)."""
    return preparer_chiffre(image, seuil, (0.0, 0.0, 1.0, 1.0), hauteur)


def ocr_chrono(outils, tmp, seuils=(170, 190, 210)):
    """`ocr(image PIL) -> texte` du chrono (chiffres, `:` et `.`) : 3 seuils de binarisation, valeur acceptée si ≥ 2 lectures de format valide sont
    identiques (essai sur 5 recadrages réels : 170 seul manque `00:06.760`, 190-210 le lisent ; fond clair « New Record » : illisible = vide, jamais
    deviné) ; sinon texte vide. Ne lève jamais."""
    from pathlib import Path
    from collections import Counter
    compteur = [0]

    def ocr(image):
        lues = []
        for seuil in seuils:
            try:
                compteur[0] += 1
                png = Path(tmp) / f"_chrono_{compteur[0]}.png"
                preparer_chrono(image, seuil).save(png)
                try:
                    v = lire_chrono(outils.ocr(png, langues="eng", psm=7, timeout=30, extra=["-c", "tessedit_char_whitelist=0123456789:."]))
                finally:
                    png.unlink(missing_ok=True)
                if v is not None:
                    lues.append(v)
            except Exception:
                continue
        if not lues:
            return ""
        v, n = Counter(lues).most_common(1)[0]
        return f"00:{v:06.3f}" if n >= 2 and v < 60 else (f"{int(v // 60):02d}:{v % 60:06.3f}" if n >= 2 else "")
    return ocr


def ajouter_t_game(evenements, recadrages_chrono, ocr, tolerance=0.5):
    """`t_game` de chaque événement : chrono lu sur le recadrage 1080p le plus proche de l'événement (± `tolerance` s), None si le chrono n'est pas
    affiché ou illisible. `recadrages_chrono` = {t: image PIL de la zone `chrono`} (HUD présent seulement). Modifie et retourne `evenements`."""
    cache = {}
    for e in evenements:
        e["t_game"] = None
        if not recadrages_chrono or ocr is None:
            continue
        t = min(recadrages_chrono, key=lambda x: abs(x - e["t"]))
        if abs(t - e["t"]) > tolerance + 1e-6:
            continue
        if t not in cache:
            cache[t] = lire_chrono(ocr(recadrages_chrono[t]))
        e["t_game"] = cache[t]
    return evenements


def appliquer_v21(evenements, chrono_s, cfg):
    """SPEC §2.1 et §2.4 (v2.1). 1) Fin de run au chrono final : si le dernier `t_game` lu = `chrono_s` ± `t_game_tolerance_s`, la run se termine au 1er
    événement dont `t_game` atteint le chrono ; ce qui suit sort de la run. 2) Deux `tag` à moins de `tag_min_s` (4 s) = un seul, le premier. La coupure
    se fait AVANT le filtre des `tag` (le dernier événement lu, tag compris, fixe la fin). -> (événements, t_fin | None)."""
    ev = sorted(evenements, key=lambda e: e["t"])
    t_fin = None
    lus = [e for e in ev if e.get("t_game") is not None]
    if chrono_s and lus and abs(lus[-1]["t_game"] - chrono_s) <= cfg.get("t_game_tolerance_s", 0.5):
        premier = next((e for e in ev if e.get("t_game") is not None and e["t_game"] >= chrono_s - 0.05), None)
        if premier is not None:
            t_fin = premier["t"]
            ev = [e for e in ev if e["t"] <= t_fin]
    sortie, dernier = [], None
    for e in ev:
        if e["slot"] == "tag":
            if dernier is not None and e["t"] - dernier < cfg.get("tag_min_s", 4.0):
                continue
            dernier = e["t"]
        sortie.append(e)
    return sortie, t_fin


def debut_derniere_run(presents, t_fin, coupure_s=10.0, pas=0.5):
    """Début (s) du dernier groupe de segments de HUD avant `t_fin` : on remonte tant que la coupure entre deux segments est ≤ `coupure_s`
    (cinématique d'ultime ≈ 6-7 s) ; une coupure plus longue = une autre tentative (a-923ClD9Rc : coupure de 13,5 s à 43-56,5 s). None si pas de HUD."""
    ts = sorted(t for t, v in (presents or {}).items() if v and t < t_fin)
    if not ts:
        return None
    debut = ts[-1]
    for t in reversed(ts[:-1]):
        if debut - t > coupure_s + pas + 1e-6:
            break
        debut = t
    return debut


def temps_sans_hud(presents, t_debut, t_fin, pas):
    """Secondes sans HUD entre les bornes (écran noir, cinématique d'ultime) : le chrono de jeu s'y arrête. `presents` = {t: bool} (ancre) ;
    None si la présence du HUD n'est pas connue. Chaque image compte `pas` s."""
    if not presents or t_debut is None or t_fin is None:
        return None
    ts = [t for t in presents if t_debut <= t < t_fin]
    return round(sum(pas for t in ts if not presents[t]), 2) if ts else None


def mesurer_animations(frames, zones, evenements, cfg):
    """v12 (mesure_animation) [À VÉRIFIER : hypothèse non confirmée en jeu] : durée d'animation après chaque appui sur une compétence.
    Instant d'appui affiné à l'image près (`t_appui`) : première image, dans [t − avant_s, t + 1/fps], où le bouton pressé passe sous
    `pret_ratio` × sa luminance d'avant. Fin d'animation (`anim_fin`) : hypothèse = les AUTRES boutons prêts s'assombrissent pendant
    l'animation ; fin = première image après l'appui où tous repassent au-dessus de `retour` × leur niveau d'avant, après être descendus sous
    `baisse` ×. Pas de baisse visible -> `anim_s` = None. Plafond `max_s`. Modifie `evenements` en place ; retourne le nombre de mesures."""
    m = cfg.get("mesure_animation") or {}
    if not frames or not m.get("actif", True):
        return 0
    boutons = [b for b in BOUTONS_HUNTER + BOUTONS_SJW if zones.get(b)]
    if not boutons:
        return 0
    ts = [t for t, _ in frames]
    lum = {b: [luminance(im, zones[b]) for _, im in frames] for b in boutons}
    pas = (ts[-1] - ts[0]) / max(len(ts) - 1, 1) if len(ts) > 1 else 0.1
    avant_s, max_s = m.get("avant_s", 1.0), m.get("max_s", 3.0)
    pret, baisse, retour = m.get("pret_ratio", 0.8), m.get("baisse", 0.85), m.get("retour", 0.92)
    n = 0
    for e in evenements:
        b = e.get("slot")
        if b not in boutons:
            continue
        idx = [k for k, t in enumerate(ts) if e["t"] - avant_s - 1e-6 <= t <= e["t"] + pas + 1e-6]
        if len(idx) < 2:
            continue
        ref = max(lum[b][idx[0]], 1e-6)
        k0 = next((k for k in idx if lum[b][k] < pret * ref), None)
        if k0 is None:
            continue
        e["t_appui"] = round(ts[k0], 2)
        k_av = [k for k in range(len(ts)) if ts[k0] - avant_s - 1e-6 <= ts[k] < ts[k0]]
        if not k_av:
            continue
        autres = {o: sum(lum[o][k] for k in k_av) / len(k_av) for o in boutons if o != b}
        seuil_pret = m.get("niveau_pret_min", cfg.get("visible_luminance", 30))
        autres = {o: v for o, v in autres.items() if v >= seuil_pret}
        if not autres:
            continue
        descendu, fin = False, None
        for k in range(k0 + 1, len(ts)):
            if ts[k] - ts[k0] > max_s + 1e-6:
                break
            bas = [lum[o][k] < baisse * v for o, v in autres.items()]
            if all(bas):
                descendu = True
            elif descendu and all(lum[o][k] >= retour * v for o, v in autres.items()):
                fin = ts[k]
                break
        if descendu:
            fin = fin if fin is not None else min(ts[k0] + max_s, ts[-1])
            e["anim_fin"] = round(fin, 2)
            e["anim_s"] = round(fin - ts[k0], 2)
            n += 1
    return n


def series_fines(frames, zones):
    """Séries de luminance des boutons à chaque image du relevé (fps), pour relire les animations sans retélécharger la vidéo (aucune image)."""
    boutons = [b for b in BOUTONS_HUNTER + BOUTONS_SJW if zones.get(b)]
    return {"t": [round(t, 2) for t, _ in frames], "luminance": {b: [round(luminance(im, zones[b]), 1) for _, im in frames] for b in boutons}}


def ecrire_animations(ctx, run_index, evenements, fines, cfg, racine=RACINE):
    """v12 : mesures d'animation d'une run dans `<semaine>/_animations_<mode>.json` (le fichier de la vidéo garde le format de la SPEC §3) et séries
    fines dans `_crops/<video_id>_fine_run<i>.json`. Retourne le nombre d'animations mesurées."""
    dossier = Path(racine) / "data" / "rotations" / ctx["week"] / ctx["mode"]
    (dossier / "_crops").mkdir(parents=True, exist_ok=True)
    (dossier / "_crops" / f"{ctx['video_id']}_fine_run{run_index}.json").write_text(json.dumps(fines, ensure_ascii=False) + "\n", encoding="utf-8")
    f = dossier.parent / f"_animations_{ctx['mode']}.json"
    tous = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    m = cfg.get("mesure_animation") or {}
    v = tous.get(ctx["video_id"]) or {}
    if v.get("version") != m.get("version", 1):
        v = {"version": m.get("version", 1), "confidence": "a_verifier", "methode": m.get("methode", "baisse des autres boutons"), "runs": {}}
    mesures = [{k: e.get(k) for k in ("t", "hunter", "slot", "t_appui", "anim_fin", "anim_s")} for e in sorted(evenements, key=lambda e: e["t"])
               if e.get("slot") in BOUTONS_HUNTER + BOUTONS_SJW and "t_appui" in e]
    v["runs"][str(run_index)] = mesures
    tous[ctx["video_id"]] = v
    f.write_text(json.dumps(tous, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return sum(1 for x in mesures if x.get("anim_s") is not None)


def animations_a_jour(semaine, mode, video_id, cfg=None, racine=RACINE):
    """Vrai si `_animations_<mode>.json` contient déjà la mesure de cette vidéo à la version courante de `mesure_animation`."""
    cfg = cfg or charger_config()
    f = Path(racine) / "data" / "rotations" / semaine / f"_animations_{mode}.json"
    if not f.exists():
        return False
    v = (json.loads(f.read_text(encoding="utf-8")) or {}).get(video_id) or {}
    return v.get("version") == (cfg.get("mesure_animation") or {}).get("version", 1)


def construire_run(index, t_debut, t_fin, evenements, limites, sans_hud_s=None):
    """Objet `runs[i]` de la SPEC §3 : `t_run` = t − run_start_t ; trigger seulement pour `tag`. `sans_hud_s` : temps sans HUD (optionnel)."""
    sortie = []
    for e in sorted(evenements, key=lambda e: e["t"]):
        x = {"t": round(e["t"], 2), "t_run": round(e["t"] - t_debut, 2), "hunter": e["hunter"], "slot": e["slot"], "skill_id": e.get("skill_id"),
             "trigger": e.get("trigger") if e["slot"] == "tag" else None, "cooldown_read": e.get("cooldown_read"), "t_game": e.get("t_game"), "source": e["source"],
             "confidence": e.get("confidence", "a_verifier")}
        sortie.append(x)
    run = {"run_index": index, "run_start_t": round(t_debut, 2) if t_debut is not None else None,
           "run_end_t": round(t_fin, 2) if t_fin is not None else None,
           "duration_s": round(t_fin - t_debut, 2) if t_debut is not None and t_fin is not None else None,
           "events": sortie, "limites": list(dict.fromkeys(limites))}
    if sans_hud_s is not None:
        run["sans_hud_s"] = sans_hud_s
    return run


def fichier(ctx, runs):
    return {"spec": 1, "video_id": ctx["video_id"], "week": ctx["week"], "mode": ctx["mode"], "gate": ctx.get("gate"), "run_id": ctx.get("run_id"), "runs": runs}


# --- critères d'acceptation (SPEC §4, BOT) ---------------------------------------------------------------------------------

def controles_bot(fich, chrono_s=None, t_composition=None, phases=(), db=None, tolerance=1.0):
    """[(nom, ok | None, détail)] — critères SPEC_ROTATION §4 (v1.4). `None` = non évaluable (donnée absente ou inconnue).
    1 durée ≥ chrono − 0,5 s ; 2 fin avant la composition (temps connu et > 0) ; 3 ≥ 1 événement SJW ; 4 ≥ 1 événement par chasseur actif
    identifié ; 5 aucune recharge relancée trop tôt ; 6 `t_game` (si lu) croissant, dernier ≤ chrono, phases du Results dans [1er t_game ; chrono]."""
    db = db or {}
    r = (fich.get("runs") or [{}])[0]
    ev = r.get("events") or []
    sortie = []
    d = r.get("duration_s")
    sortie.append(("durée ≥ chrono − 0,5 s", None if d is None or chrono_s is None else d >= chrono_s - 0.5,
                   f"durée {d} s, chrono {chrono_s} s" + ("" if d is None or chrono_s is None else f" (×{d / chrono_s:.1f})")))
    fin = r.get("run_end_t")
    connu = bool(t_composition)          # 0 ou None = temps de composition inconnu (a-923, Lt84)
    sortie.append(("fin avant la composition", None if fin is None or not connu else fin < t_composition, f"fin {fin} s, composition {t_composition} s"))
    sjw = any(e["hunter"] == "sjw" for e in ev)
    sortie.append(("≥ 1 événement SJW", sjw if ev else None, f"{sum(1 for e in ev if e['hunter'] == 'sjw')} événement(s)"))
    chasseurs = {e["hunter"] for e in ev if e["hunter"] not in ("sjw", "inconnu")}
    actifs = {e["hunter"] for e in ev if e["slot"] == "tag" and e["hunter"] not in ("sjw", "inconnu")}
    sortie.append(("≥ 1 événement par chasseur actif identifié", None if not actifs else actifs <= chasseurs, f"actifs identifiés {sorted(actifs)}, avec événement {sorted(chasseurs)}"))
    trop_tot, derniers = [], {}
    for e in ev:
        base = recharge_base(db, e["hunter"], e["slot"], e.get("skill_id"))
        cle = (e["hunter"], e["slot"])
        if base is not None and cle in derniers and e["t"] - derniers[cle] < base - tolerance:
            trop_tot.append(f"{e['hunter']}/{e['slot']} à {e['t']} s")
        derniers[cle] = e["t"]
    sortie.append(("aucune recharge relancée trop tôt", (not trop_tot) if ev else None, "; ".join(trop_tot) or "ok"))
    tg = [e["t_game"] for e in sorted(ev, key=lambda e: e["t"]) if e.get("t_game") is not None]
    ph = [p for p in phases if p is not None]
    if not tg or chrono_s is None:
        sortie.append(("t_game croissant, ≤ chrono, phases dans la fenêtre", None, "chrono du HUD non lu"))
    else:
        croissant = all(b >= a for a, b in zip(tg, tg[1:]))
        borne = tg[-1] <= chrono_s
        # le dernier chrono de phase = le chrono : « dans [1er t_game ; dernier t_game] » est impossible tant que le dernier t_game < chrono → fenêtre [1er ; chrono]
        phases_ok = all(tg[0] <= p <= chrono_s + 0.5 for p in ph) if ph else None
        ok = croissant and borne and (phases_ok is not False)
        sortie.append(("t_game croissant, ≤ chrono, phases dans la fenêtre", ok,
                       f"{len(tg)} lecture(s) {tg[0]}→{tg[-1]} s ; croissant {croissant} ; dernier ≤ chrono {borne} ; phases {ph} ({'non évaluable' if phases_ok is None else phases_ok})"
                       + (f" ; phases incomplètes ({len(ph)} lue(s) sur 3) : chrono de contrôle = score de la ligne" if 0 < len(ph) < 3 else "")))
    return sortie


# --- rapport -------------------------------------------------------------------------------------------------------------

def rapport(semaine, racine=RACINE):
    """Texte de `data/rotations/<semaine>/_rapport.md` : une ligne par vidéo (événements, `a_verifier`, limites)."""
    dossier = Path(racine) / "data" / "rotations" / semaine
    lignes = [f"# Rapport des rotations — semaine {semaine}", ""]
    fichiers = sorted(dossier.glob("*/*.json")) if dossier.exists() else []
    f_ctrl = dossier / "_controles.json"
    controles = json.loads(f_ctrl.read_text(encoding="utf-8")) if f_ctrl.exists() else {}
    if not fichiers:
        lignes.append("Aucune rotation relevée.")
    for f in fichiers:
        d = json.loads(f.read_text(encoding="utf-8"))
        for r in d["runs"]:
            ev = r["events"]
            lignes.append(f"- {d['mode']} · {d['video_id']} · run {r['run_index']} : {len(ev)} événement(s), "
                          f"{sum(1 for e in ev if e['confidence'] != 'sur')} à vérifier, durée {r['duration_s']} s, limites : {', '.join(r['limites']) or 'aucune'}"
                          + (f", recharges-entamees : {r['recharges_entamees']}" if r.get("recharges_entamees") else ""))
            for nom, ok, detail in controles.get(d["video_id"]) or []:
                lignes.append(f"  - {'OK' if ok else ('NON ÉVALUABLE' if ok is None else 'ÉCHEC')} : {nom} ({detail})")
    return "\n".join(lignes) + "\n"


def ecrire(ctx, fich, racine=RACINE, controles=None):
    """Écrit `<video_id>.json` (format de la SPEC §3, sans champ en plus), les contrôles d'acceptation dans `_controles.json` et le rapport de la
    semaine ; retourne le chemin."""
    dossier = Path(racine) / "data" / "rotations" / ctx["week"] / ctx["mode"]
    dossier.mkdir(parents=True, exist_ok=True)
    f_ctrl = dossier.parent / "_controles.json"
    if controles is not None:
        tous = json.loads(f_ctrl.read_text(encoding="utf-8")) if f_ctrl.exists() else {}
        tous[ctx["video_id"]] = controles
        f_ctrl.write_text(json.dumps(tous, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    chemin = dossier / f"{ctx['video_id']}.json"
    chemin.write_text(json.dumps(fich, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (dossier.parent / "_rapport.md").write_text(rapport(ctx["week"], racine), encoding="utf-8")
    return chemin


# --- sélection et passage PC ---------------------------------------------------------------------------------------------

def selection(semaine, racine=RACINE, cfg=None, config_builds=None):
    """[(mode, ligne)] : top `top` (3) de chaque groupe (mode ; pour HOTM, mode + porte) des modes de `cfg.modes` (BOT d'abord, puis POC, GB, HOTM ;
    lignes provisoires acceptées), dans l'ordre du classement. v2.1 : POC, GB et HOTM comme le BOT."""
    import builds
    cfg = cfg or charger_config()
    top = builds.modes_du_top(semaine, racine, config_builds or builds.charger_config())
    sortie = []
    for mode in cfg.get("modes", ["bot"]):
        du_mode = [(n, l) for n, l in top if (l.get("mode") or n.split("-")[0]) == mode]
        groupes = {}
        for n, l in du_mode:                      # HOTM : un groupe par porte (fichier hotm-gate-<n>) ; sinon un seul groupe
            groupes.setdefault(n, []).append(l)
        for lignes in groupes.values():
            sortie += [(mode, l) for l in lignes[:cfg.get("top", 3)]]
            # vidéos de calibration : relevées même hors du top 3 (mécanisme gardé, liste vide depuis la v2)
            sortie += [(mode, l) for l in lignes[cfg.get("top", 3):] if l.get("video_id") in cfg.get("videos_calibration", [])]
    return sortie


def videos_de_la_ligne(ligne):
    """video_id de TOUTES les vidéos de la ligne (une run par vidéo ou plusieurs dans une même vidéo), dans l'ordre des runs ; au moins `video_id`."""
    ids = [d.get("video_id") for d in (ligne.get("runs_detail") or []) if d.get("video_id")]
    ids = list(dict.fromkeys(ids)) or [ligne.get("video_id")]
    return [v for v in ids if v]


def a_traiter(semaine, processed, racine=RACINE, cfg=None, config_builds=None):
    """video_id à relever ce passage : lignes du top 3 de chaque groupe (mode, porte), sans `pc.rotation` (fait | absent | erreur) à la version
    courante, au plus `budget_par_mode` LIGNES par groupe (SPEC §1) ; toutes les vidéos d'une ligne sont relevées (une run par vidéo)."""
    cfg = cfg or charger_config()
    par_groupe, sortie = {}, []
    for mode, ligne in selection(semaine, racine, cfg, config_builds):
        groupe = (mode, ligne.get("gate"))
        restantes = []
        for vid in videos_de_la_ligne(ligne):
            p = (processed.get(vid) or {}).get("pc") or {}
            deja = p.get("rotation") in ("fait", "absent", "erreur") and p.get("rotation_version", 0) >= cfg.get("version", 1)
            if not deja and vid not in sortie:
                restantes.append(vid)
        if restantes and (par_groupe.get(groupe, 0) < cfg.get("budget_par_mode", 3) or ligne.get("video_id") in cfg.get("videos_calibration", [])):
            par_groupe[groupe] = par_groupe.get(groupe, 0) + 1
            sortie += restantes
    return sortie


def chrono_fiable(ligne):
    """Chrono BOT (s) de la ligne, sauf lecture non fiable : score `a_verifier` lu par `debut-fin` (temps de jeu non lu : YSJFLd_OXww = 14,515 s,
    une phase intermédiaire au lieu de 19,517 s) -> None (aucun contrôle ni coupure au chrono, SPEC §2.1)."""
    if ligne.get("confidence") == "a_verifier" and ligne.get("score_source") == "debut-fin":
        return None
    return (ligne.get("score") or {}).get("total")


def contexte(semaine, vid, racine=RACINE, cfg=None, config_builds=None):
    """Contexte d'une vidéo de la sélection : mode, gate, run_id, ligne, t (Results lu au tri 3-4 si connu), chrono (BOT).
    v2.1 : `runs_video` = les runs de la ligne qui sont dans CETTE vidéo [{run_index (1 = 1re run de la ligne), t_result, t_composition, skills_sjw}]
    (POC, GB : une run par équipe / groupe ; plusieurs runs dans une même vidéo possibles)."""
    for mode, ligne in selection(semaine, racine, cfg, config_builds):
        if vid not in videos_de_la_ligne(ligne):
            continue
        detail = ligne.get("runs_detail") or [{}]
        idx = [i for i, d in enumerate(detail, 1) if d.get("video_id") == vid] or [1]
        d = detail[idx[0] - 1]
        ctx = {"video_id": vid, "week": semaine, "mode": mode, "gate": ligne.get("gate"), "run_id": ligne.get("run_id"),
               "ligne": ligne, "t_result": d.get("t"), "chrono_s": chrono_fiable(ligne) if mode == "bot" else None}
        ctx["runs_video"] = []
        for i in idx:
            run = {"run_index": i, "t_result": detail[i - 1].get("t")}
            b = Path(racine) / "data" / "builds" / semaine / (ligne.get("dossier") or mode) / f"{ligne.get('run_id')}-{i}.json"
            if b.exists():          # début de l'écran de composition (le build provisoire) : la run se termine avant
                bj = json.loads(b.read_text(encoding="utf-8"))
                tc = bj.get("t_composition")
                run["t_composition"] = tc[0] if tc else None
                par_slot = {x.get("slot"): x.get("id") for x in ((bj.get("sjw") or {}).get("skills") or [])}
                run["skills_sjw"] = {"sjw_skill_1": par_slot.get("skill_1"), "sjw_skill_2": par_slot.get("skill_2"),
                                     "sjw_ultimate": par_slot.get("ultimate"), "sjw_qte": par_slot.get("qte_1")}       # id de la compétence (build)
            ctx["runs_video"].append(run)
        if ctx["runs_video"] and "t_composition" in ctx["runs_video"][0]:
            ctx["t_composition"] = ctx["runs_video"][0]["t_composition"]
            ctx["skills_sjw"] = ctx["runs_video"][0]["skills_sjw"]
        lec = Path(racine) / "data" / "runs" / semaine / "_lectures.json"
        if mode == "bot" and lec.exists():
            for l in json.loads(lec.read_text(encoding="utf-8")):
                if l.get("video_id") == vid and l.get("mode") == "bot" and (l.get("detail") or {}).get("phases"):
                    ctx["phases"] = [p for p in l["detail"]["phases"] if isinstance(p, (int, float))]
                    break
        return ctx
    return None


def diagnostic_crops(ctx, frames, cfg, racine=RACINE):
    """Zones du HUD non calibrées : quelques recadrages de GRANDES zones (jamais l'image entière, SPEC §2.7) pour la calibration, dans
    `data/rotations/<semaine>/<mode>/_crops/`. Retourne les chemins écrits."""
    d = cfg.get("diagnostic") or {}
    if not frames or not d.get("zones"):
        return []
    dossier = Path(racine) / "data" / "rotations" / ctx["week"] / ctx["mode"] / "_crops"
    dossier.mkdir(parents=True, exist_ok=True)
    pas = max(1, len(frames) // (d.get("images", 3) + 1))
    ecrits = []
    for k in range(1, d.get("images", 3) + 1):
        t, im = frames[min(k * pas, len(frames) - 1)]
        for nom, zone in d["zones"].items():
            c = recadrer(im.convert("RGB"), zone)
            c.thumbnail((d.get("largeur", 960), d.get("largeur", 960)))
            f = dossier / f"{ctx['video_id']}_{nom}_{int(t * 10):05d}.jpg"
            c.save(f, quality=85)
            ecrits.append(f)
    return ecrits


def diagnostic_chrono(ctx, frames, cfg, racine=RACINE):
    """`zones.chrono` non calibrée : 3 recadrages du HAUT de l'image (≤ 960 px, jamais l'image entière, SPEC §2.7) pour trouver le chrono du combat,
    dans `_crops/` ; à supprimer au commit qui fixe la zone. Retourne les chemins écrits."""
    if not frames:
        return []
    dossier = Path(racine) / "data" / "rotations" / ctx["week"] / ctx["mode"] / "_crops"
    dossier.mkdir(parents=True, exist_ok=True)
    pas = max(1, len(frames) // 4)
    ecrits = []
    for k in (1, 2, 3):
        t, im = frames[min(k * pas, len(frames) - 1)]
        c = recadrer(im.convert("RGB"), cfg.get("diagnostic_chrono_zone", [0.0, 0.0, 1.0, 0.45]))
        c.thumbnail((960, 960))
        f = dossier / f"{ctx['video_id']}_chrono_{int(t * 10):05d}.jpg"
        c.save(f, quality=85)
        ecrits.append(f)
    return ecrits


def diagnostic_portrait(ctx, frames, zone, evenements, cfg, racine=RACINE):
    """v2.2 : UN recadrage du portrait (zone seule, ≤ 480 px, SPEC §2.7) par vidéo dans `_crops/`, pris 1 s après le 1er `tag` (le chiffre de recharge du
    changement y est affiché) sinon au milieu de la run, pour confirmer la position du chiffre (`portrait_masque`). Retourne le chemin ou None."""
    if not frames or not zone:
        return None
    dossier = Path(racine) / "data" / "rotations" / ctx["week"] / ctx["mode"] / "_crops"
    f = dossier / f"{ctx['video_id']}_portrait.jpg"
    if f.exists():
        return f
    tags = [e["t"] for e in evenements if e.get("slot") == "tag"]
    cible = tags[0] + 1.0 if tags else frames[len(frames) // 2][0]
    t, im = min(frames, key=lambda x: abs(x[0] - cible))
    dossier.mkdir(parents=True, exist_ok=True)
    c = recadrer(im.convert("RGB"), zone)
    c.thumbnail((480, 480))
    c.save(f, quality=90)
    return f


def planche_zones(ctx, images, zones, cfg, racine=RACINE, extra=None):
    """Calibration : une planche (lignes = boutons calibrés, colonnes = une image tous les `scan_pas_s`) des recadrages des SEULES zones de boutons
    (jamais l'image entière, SPEC §2.7) + les séries de luminance, dans `_crops/` du mode. Seulement si `cfg.planche` est vrai. Retourne le chemin."""
    if not cfg.get("planche") or not images:
        return None
    from PIL import Image, ImageDraw
    noms = [b for b in BOUTONS_HUNTER + BOUTONS_SJW + ("portrait", "ancre") if zones.get(b)]
    if not noms:
        return None
    ts = sorted(images)
    lc, hc = 46, 50
    feuille = Image.new("RGB", (lc * len(ts), 14 + hc * len(noms)), "black")
    dessin = ImageDraw.Draw(feuille)
    for j, t in enumerate(ts):
        if abs(t - round(t)) < 1e-6 and int(round(t)) % 2 == 0:
            dessin.text((j * lc + 2, 1), f"{t:g}s", fill=(255, 255, 0))
        for i, nom in enumerate(noms):
            feuille.paste(recadrer(images[t].convert("RGB"), zones[nom]).resize((lc, hc)), (j * lc, 14 + i * hc))
    dossier = Path(racine) / "data" / "rotations" / ctx["week"] / ctx["mode"] / "_crops"
    dossier.mkdir(parents=True, exist_ok=True)
    f = dossier / f"{ctx['video_id']}_planche.jpg"
    feuille.convert("RGB").save(f, quality=80)
    (dossier / f"{ctx['video_id']}_series.json").write_text(json.dumps(
        {"pas_s": cfg.get("scan_pas_s", 0.5), "lignes": noms, "t": ts, "luminance": {n: [round(luminance(images[t], zones[n]), 1) for t in ts] for n in noms}},
        indent=0), encoding="utf-8")
    if extra:
        (dossier / f"{ctx['video_id']}_ocr.json").write_text(json.dumps(extra, ensure_ascii=False, indent=0), encoding="utf-8")
    return f


def passage_video(outils, chemin, ctx, cfg, db, tmp, journal=lambda m: None, ocr=None, cartes=None, racine=RACINE, duree_s=None, t_composition=None, ocr_t=None):
    """Relevé d'UNE vidéo déjà téléchargée. Retourne l'état de `pc.rotation` : `fait` | `absent` | `erreur`. Bornes : début = 1re image où un bouton de
    compétence est visible (balayage à `scan_pas_s`), fin = `t_result` (Results lu aux tris 3-4) sinon dernière image avec HUD (`bornes-incertaines`).
    v2.1 : une entrée de `runs[]` par run de la ligne présente dans la vidéo (`ctx.runs_video`, triées par Results) ; la 2e run d'une même vidéo
    commence après le Results de la 1re. Réglages propres au mode : `cfg.par_mode.<mode>` (fps, durée max : POC/GB/HOTM durent plus que le BOT)."""
    cfg = {**cfg, **((cfg.get("par_mode") or {}).get(ctx["mode"]) or {})}
    zones = {k: v for k, v in (cfg.get("zones") or {}).items() if v}
    presents_scan = None
    runs_spec = sorted(ctx.get("runs_video") or [{"run_index": 1, "t_result": ctx.get("t_result"), "t_composition": ctx.get("t_composition"),
                                                  "skills_sjw": ctx.get("skills_sjw")}], key=lambda r: (r.get("t_result") is None, r.get("t_result") or 0))
    fins = [r["t_result"] for r in runs_spec if r.get("t_result")]
    fin_max = min(max(fins) if fins else (duree_s or 60), cfg.get("duree_max_s", 120))
    balayage = outils.images(chemin, [(0, fin_max, cfg.get("scan_pas_s", 0.5))], tmp, prefixe="rs", hauteur=cfg.get("hauteur", 720))
    from PIL import Image
    images = {t: Image.open(p).convert("RGB") for t, p in balayage}

    def sans_releve(limite):
        ecrire(ctx, fichier(ctx, [construire_run(r["run_index"], None, None, [], [limite]) for r in runs_spec]), racine)

    if images and not format_16_9(next(iter(images.values())).size):
        sans_releve("format")
        return "absent"
    if not any(zones.get(b) for b in BOUTONS_HUNTER + BOUTONS_SJW):
        diagnostic_crops(ctx, sorted(images.items()), cfg, racine)
        sans_releve("hud-non-trouve")
        journal("  rotation : HUD non calibré (config/rotation.json), recadrages de calibration gardés")
        return "absent"
    if zones.get("ancre"):
        pres = hud_present([(t, vignette(im, zones["ancre"])) for t, im in sorted(images.items())], cfg.get("ancre_corr", 0.4))
        visibles_tous = [t for t in sorted(pres) if pres[t]]
        presents_scan = dict(pres)
    else:
        visibles_tous = [t for t, im in sorted(images.items()) if any(luminance(im, zones[b]) >= cfg.get("visible_luminance", 30) for b in zones if b in BOUTONS_HUNTER + BOUTONS_SJW)]
    if not visibles_tous:
        sans_releve("hud-non-trouve")
        return "absent"
    pas = 1 / cfg.get("fps", 10)
    sjw_defaut = ctx.get("skills_sjw") or {}
    runs, t_min = [], 0.0
    for spec in runs_spec:
        limites = []
        visibles = [t for t in visibles_tous if t >= t_min]
        if not visibles:                                  # aucune image de HUD pour cette run (fin de la run précédente trop proche)
            runs.append(construire_run(spec["run_index"], None, None, [], ["hud-non-trouve"]))
            continue
        t_debut = visibles[0]
        if spec.get("t_result"):
            t_fin = float(spec["t_result"])
        else:
            t_fin = visibles[-1] + cfg.get("scan_pas_s", 0.5)
            limites.append("bornes-incertaines")
        if presents_scan:           # v1.4 : la run = dernier groupe de segments de HUD avant la fin (écran Results), pas tout le HUD
            debut2 = debut_derniere_run({t: v for t, v in presents_scan.items() if t >= t_min}, t_fin, cfg.get("coupure_run_s", 10.0), cfg.get("scan_pas_s", 0.5))
            if debut2 is not None and debut2 > t_debut:
                limites.append("essais-precedents")
                t_debut = debut2
        lectures, chrono_crops = None, {}
        if cfg.get("detection") == "ocr" and ocr and cfg.get("hauteur_ocr"):
            boutons = [b for b in BOUTONS_HUNTER + BOUTONS_SJW if zones.get(b)]
            pas_ocr = cfg.get("ocr_pas_s", 0.5)
            recadrages = []
            for t, chemin_png in outils.images(chemin, [(t_debut, max(t_fin - t_debut, pas_ocr), pas_ocr)], tmp, prefixe="ro", hauteur=cfg["hauteur_ocr"]):
                with Image.open(chemin_png) as im:
                    im = im.convert("RGB")
                    recadrages.append((t, {n: recadrer(im, zones[n]).copy() for n in boutons + (["ancre"] if zones.get("ancre") else []) + (["chrono"] if zones.get("chrono") else [])}))
                Path(chemin_png).unlink(missing_ok=True)       # v2.1 : runs longues, ne pas garder tous les PNG 1080p en tmp
            pres = hud_present([(t, vignette(zs["ancre"], [0, 0, 1, 1])) for t, zs in recadrages], cfg.get("ancre_corr", 0.4)) if zones.get("ancre") else {}
            brut = []
            lectures = lectures_ocr(recadrages, boutons, ocr, pres, brut)
            chrono_crops = {t: zs["chrono"] for t, zs in recadrages if "chrono" in zs and pres.get(t, True)}
            extra = {"hauteur": cfg["hauteur_ocr"], "hud": {str(t): bool(v) for t, v in pres.items()},
                     "brut": {b: [[t, x] for bb, t, x in brut if bb == b] for b in boutons}}
        else:
            extra = None
        if spec is runs_spec[0]:
            planche_zones(ctx, images, zones, cfg, racine, extra)
        frames = [(t, Image.open(p).convert("RGB")) for t, p in outils.images(chemin, [(t_debut, max(t_fin - t_debut, pas), pas)], tmp, prefixe="rf", hauteur=cfg.get("hauteur", 720))]
        sjw = spec.get("skills_sjw") or sjw_defaut
        evenements, lim = releves_run(frames, zones, cfg, db, cartes, sjw, ocr, t_debut, lectures)
        m_anim = cfg.get("mesure_animation") or {}
        if m_anim.get("actif") and ctx["mode"] in m_anim.get("modes", ["bot"]):        # v12 : animations (avant le recalage v2.1 des événements)
            try:
                n_anim = mesurer_animations(frames, zones, evenements, cfg)
                ecrire_animations(ctx, spec["run_index"], evenements, series_fines(frames, zones), cfg, racine)
                journal(f"  animations mesurées : {n_anim} [à vérifier]")
            except Exception as e:                 # la mesure ne doit jamais faire échouer le relevé
                journal(f"  animations : erreur {e}")
        if zones.get("chrono"):                 # t_game : chrono du combat lu dans le HUD (SPEC §2.4)
            ajouter_t_game(evenements, chrono_crops, ocr_t, cfg.get("t_game_tolerance_s", 0.5))
        elif spec is runs_spec[0]:              # zone à calibrer : grands recadrages du haut de l'image (≤ 960 px, 3 instants)
            diagnostic_chrono(ctx, frames, cfg, racine)
        entamees = getattr(releves_run, "recharges_entamees", 0)
        if zones.get("portrait"):
            diagnostic_portrait(ctx, frames, zones["portrait"], evenements, cfg, racine)
        evenements, t_cut = appliquer_v21(evenements, ctx.get("chrono_s"), cfg)         # v2.1 : fin de run au chrono final, `tag` espacés de `tag_min_s`
        if t_cut is not None and t_cut < t_fin:
            t_fin = t_cut
        chrono = ctx.get("chrono_s")
        duree = (t_fin - t_debut) if t_fin is not None else None
        if chrono and duree and duree > cfg.get("duree_max_facteur", 2.5) * chrono:
            limites.append("bornes-incertaines")
        runs.append(construire_run(spec["run_index"], t_debut, t_fin, evenements, limites + lim, temps_sans_hud(presents_scan, t_debut, t_fin, cfg.get("scan_pas_s", 0.5))))
        if entamees:
            runs[-1]["recharges_entamees"] = entamees
        t_min = t_fin
    fich = fichier(ctx, runs)
    tc = t_composition if t_composition is not None else ctx.get("t_composition")
    controles = [list(c) for c in controles_bot(fich, ctx.get("chrono_s"), tc, ctx.get("phases") or (), db, cfg.get("tolerance_recharge_s", 1.0))] if ctx["mode"] == "bot" else None
    ecrire(ctx, fich, racine, controles)
    return "fait"
