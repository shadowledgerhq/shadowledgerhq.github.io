"""Écran de composition dans les images d'une vidéo (SPEC_ETAPE2 §0, §1.3) : détection de l'écran, de l'onglet actif, choix
des images à analyser, et fournisseur d'images pour `builds.calculer` (PC : yt-dlp + ffmpeg, comme les tris 3-4).
Détection par la disposition (bouton d'entrée jaune + onglet actif de la colonne de gauche), pas par le texte : valable pour
toutes les langues d'interface. Réglages dans `pipeline/config/etape2.json` (`extraction`)."""
import json
import re
import tempfile
from pathlib import Path

ONGLETS = ("personnages", "artefacts", "competences", "benedictions", "noyaux")


def _np():
    import numpy as np
    return np


def bouton_present(image, cfg):
    """Le bouton jaune d'entrée (bas droite) est visible : on est sur l'écran de composition."""
    np = _np()
    a = np.asarray(image.convert("RGB")).astype(int)
    h, w = a.shape[:2]
    x0, y0, x1, y1 = cfg["extraction"]["bouton"]
    r = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    if r.size == 0:
        return False
    return float(((r[..., 0] > 200) & (r[..., 1] > 150) & (r[..., 2] < 110)).mean()) >= cfg["extraction"]["seuil_bouton"]


def onglet_actif(image, cfg):
    """Clé de l'onglet actif (`personnages`… `noyaux`) ou None : l'icône active est la plus blanche de la colonne de gauche."""
    np = _np()
    e = cfg["extraction"]["colonne_onglets"]
    a = np.asarray(image.convert("RGB")).astype(int)
    h, w = a.shape[:2]
    r, x = int(e["rayon"] * h), int(e["x"] * w)
    blancs = []
    for fy in e["y"]:
        y = int(fy * h)
        reg = a[max(0, y - r):y + r, max(0, x - r):x + r]
        blancs.append(float((reg.min(axis=2) > 205).mean()) if reg.size else 0.0)
    ordre = sorted(range(len(blancs)), key=lambda i: -blancs[i])
    meilleur, second = blancs[ordre[0]], blancs[ordre[1]]
    if meilleur < e["seuil_blanc"] or meilleur < e["rapport_2e"] * second:
        return None
    return ONGLETS[ordre[0]]


def score_composition(image, cfg):
    """v12 : note de ressemblance à l'écran de composition, même sous le seuil : part de jaune du bouton + blanc de l'icône d'onglet la plus claire.
    Sert à garder les images les plus proches quand aucune composition n'est détectée (`_non_vu`)."""
    np = _np()
    a = np.asarray(image.convert("RGB")).astype(int)
    h, w = a.shape[:2]
    x0, y0, x1, y1 = cfg["extraction"]["bouton"]
    r = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    bouton = float(((r[..., 0] > 200) & (r[..., 1] > 150) & (r[..., 2] < 110)).mean()) if r.size else 0.0
    return bouton + max(blancs_onglets(image, cfg))


def blancs_onglets(image, cfg):
    """Part de pixels blancs autour de chaque icône d'onglet (colonne de gauche), dans l'ordre de `ONGLETS`."""
    np = _np()
    e = cfg["extraction"]["colonne_onglets"]
    a = np.asarray(image.convert("RGB")).astype(int)
    h, w = a.shape[:2]
    r, x = int(e["rayon"] * h), int(e["x"] * w)
    sortie = []
    for fy in e["y"]:
        y = int(fy * h)
        reg = a[max(0, y - r):y + r, max(0, x - r):x + r]
        sortie.append(float((reg.min(axis=2) > 205).mean()) if reg.size else 0.0)
    return sortie


def sauver_non_vu(racine, mode, vid, images_t, cfg, journal=None, nombre=5):
    """v12 : composition non filmée (aucune image de composition retenue) : enregistre les `nombre` images au meilleur `score_composition`
    dans `docs/essais/composition/auto/<mode>/_non_vu/<video_id>_<t>.jpg` (960 px de large) pour que la discussion 2 tranche : vraie absence
    ou détection manquée. Jamais écrasé. Retourne les chemins écrits."""
    if not images_t or not (cfg.get("extraction") or {}).get("sauver_non_vu", True):
        return []
    dossier = Path(racine) / "docs" / "essais" / "composition" / "auto" / (mode or "inconnu") / "_non_vu"
    ecrits = []
    for t, im in sorted(images_t, key=lambda x: -score_composition(x[1], cfg))[:nombre]:
        f = dossier / f"{vid}_{int(t)}.jpg"
        if f.exists():
            continue
        im = im.convert("RGB")
        if im.size[0] > 960:
            im = im.resize((960, round(im.size[1] * 960 / im.size[0])))
        dossier.mkdir(parents=True, exist_ok=True)
        im.save(f, quality=80)
        ecrits.append(f)
    if ecrits and journal:
        journal(f"  composition {vid} : non filmée, {len(ecrits)} image(s) proches gardées dans docs/essais/composition/auto/{mode}/_non_vu/")
    return ecrits


def analyser_image(image, cfg):
    """Onglet de l'écran de composition vu sur l'image, ou None (autre écran, onglet douteux, image de transition)."""
    return onglet_actif(image, cfg) if bouton_present(image, cfg) else None


def _sans_debut_de_visite(l, ignorer, ecart):
    """Retire les `ignorer` premières images de chaque visite d'un onglet (images consécutives, écart ≤ `ecart` s) :
    juste après le changement d'onglet, les icônes ne sont pas encore affichées (fondu : le fond/portrait se voit à leur place).
    Une visite d'une seule image est gardée telle quelle."""
    if not ignorer:
        return l
    visites, cur = [], []
    for t, im in l:
        if cur and t - cur[-1][0] > ecart:
            visites.append(cur)
            cur = []
        cur.append((t, im))
    if cur:
        visites.append(cur)
    return [x for v in visites for x in (v[ignorer:] if len(v) > ignorer else v)]


def choisir_images(images_t, cfg):
    """`images_t` = [(t, image)] dans l'ordre du temps. Retourne ({onglet: [images]}, [t_min, t_max]) : au plus
    `max_par_onglet` images par onglet, réparties sur la durée où l'onglet est vu ; ([], None) si aucune."""
    n = cfg["extraction"]["max_par_onglet"]
    par = {}
    diag = {"images": len(images_t), "ecran": 0, "onglet_douteux": 0}
    blancs_max = [0.0] * len(ONGLETS)          # v12 : plus fort blanc vu par onglet, pour diagnostiquer un onglet jamais reconnu (noyaux BOT)
    for t, im in images_t:
        if bouton_present(im, cfg):
            blancs_max = [max(a, b) for a, b in zip(blancs_max, blancs_onglets(im, cfg))]
        o = analyser_image(im, cfg)
        if bouton_present(im, cfg):
            diag["ecran"] += 1
            diag["onglet_douteux"] += 0 if o else 1
        if o:
            par.setdefault(o, []).append((t, im))
    sortie, temps = {}, []
    diag["blancs_max"] = {o: round(b, 3) for o, b in zip(ONGLETS, blancs_max)}
    diag["vues"], diag["retenues"] = {}, {}               # trace : images vues par onglet, instants (s) des images gardées
    ignorer = cfg["extraction"].get("ignorer_debut", 0)
    ecart = cfg["extraction"].get("visite_ecart_s", 3)
    for o, l in par.items():
        temps += [t for t, _ in l]                       # fenêtre de composition : toutes les images vues
        l = _sans_debut_de_visite(l, ignorer, ecart)
        pas = max(1, len(l) // n)
        choisies = l[::pas][:n]
        sortie[o] = [im for _, im in choisies]
        diag["vues"][o] = len(par[o])
        diag["retenues"][o] = [round(float(t), 2) for t, _ in choisies]
    choisir_images.diagnostic = diag
    return sortie, ([min(temps), max(temps)] if temps else None)


def _gris(image, largeur=320):
    np = _np()
    h = max(1, round(image.height * largeur / image.width))
    return np.asarray(image.convert("L").resize((largeur, h))).astype(float)


def instabilites(images):
    """Pour chaque image d'une suite serrée, écart moyen (niveaux de gris) avec la plus ressemblante de ses voisines
    (précédente, suivante) : faible = écran stable. Pendant un fondu, l'image diffère des deux voisines."""
    g = [_gris(im) for im in images]
    d = [float(abs(g[i] - g[i + 1]).mean()) for i in range(len(g) - 1)]
    sortie = []
    for i in range(len(g)):
        voisins = ([d[i - 1]] if i > 0 else []) + ([d[i]] if i < len(d) else [])
        sortie.append(max(voisins) if voisins else 0.0)      # max : stable seulement si les deux voisines lui ressemblent
    return sortie


def choisir_stables(images_t, cfg):
    """`images_t` = [(t, image)] serrées (≈ 0,5 s). Retourne {onglet: [indices dans images_t]} : par onglet, au plus
    `max_par_onglet` images parmi les plus stables (écart ≤ minimum + `stabilite_tol`), réparties dans le temps.
    Évite les images en fondu au changement d'onglet (portraits visibles, icônes pâles)."""
    e = cfg["extraction"]
    n, tol = e["max_par_onglet"], e.get("stabilite_tol", 1.5)
    inst = instabilites([im for _, im in images_t])
    par = {}
    for i, (t, im) in enumerate(images_t):
        o = analyser_image(im, cfg)
        if o:
            par.setdefault(o, []).append(i)
    sortie = {}
    for o, idx in par.items():
        mini = min(inst[i] for i in idx)
        bons = [i for i in idx if inst[i] <= mini + tol]
        pas = max(1, len(bons) // n)
        sortie[o] = bons[::pas][:n]
    return sortie


# --- v10 : équipe de l'écran de composition et images de fondu (POC) --------------------------------------------------

def numero_equipe(texte):
    """Numéro d'équipe (1 ou 2) lu dans le libellé « Team 1 » / « 1팀 » / « パーティ2 » ; None si illisible ou ambigu."""
    t = texte or ""
    m = re.search(r"(?:team|party|パーティ|チーム|팀)\s*([12])\b", t, re.I) or re.search(r"\b([12])\s*(?:팀|team)", t, re.I)
    if m:
        return int(m.group(1))
    chiffres = set(re.findall(r"[0-9]", t))
    return int(chiffres.pop()) if len(chiffres) == 1 and chiffres <= {"1", "2"} else None


def lire_equipe(outils, image, cfg, onglet, mode="poc", dossier=None):
    """Équipe (1, 2 ou None) de l'image d'un onglet : OCR de `zones.<mode>.<onglet>.equipe.label`. Sans zone ni OCR : None."""
    zone = (((cfg.get("zones") or {}).get(mode) or {}).get(onglet) or {}).get("equipe", {}).get("label")
    if not zone or not hasattr(outils, "recadrer") or not hasattr(outils, "ocr"):
        return None
    with tempfile.TemporaryDirectory(dir=dossier) as tmp:
        png = Path(tmp) / "equipe.png"
        image.convert("RGB").save(png)
        langues = cfg["extraction"].get("equipe_langues")
        for seuil in (170, None, 140):
            try:
                n = numero_equipe(outils.ocr(outils.recadrer(png, zone, 3, seuil), langues, 7, 20))
            except Exception:                       # OCR indisponible : équipe non lue, jamais d'échec du build
                return None
            if n:
                return n
    return None


def nettete(image, zone=(0.10, 0.10, 0.95, 0.88)):
    """Netteté d'une image : variance du laplacien (niveaux de gris) sur la zone (fractions x0, y0, x1, y1). Un fondu la fait chuter."""
    np = _np()
    g = np.asarray(image.convert("L")).astype(float)
    h, w = g.shape
    g = g[int(zone[1] * h):int(zone[3] * h), int(zone[0] * w):int(zone[2] * w)]
    if g.shape[0] < 3 or g.shape[1] < 3:
        return 0.0
    lap = g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] - 4 * g[1:-1, 1:-1]
    return float(lap.var())


def ecarter_fondus(images, cfg):
    """`images` = {onglet: [PIL]}. Écarte, par onglet, les images dont la netteté < `nettete_rapport_min` × la meilleure du même
    onglet (image prise en plein fondu). Retourne {onglet: [images]} ; au moins une image est gardée par onglet."""
    e = cfg["extraction"]
    rapport = e.get("nettete_rapport_min", 0.5)
    zone = e.get("nettete_zone") or (0.10, 0.10, 0.95, 0.88)
    sortie = {}
    for o, ims in images.items():
        if len(ims) < 2:
            sortie[o] = list(ims)
            continue
        n = [nettete(im, zone) for im in ims]
        meilleur = max(n)
        sortie[o] = [im for im, v in zip(ims, n) if v >= rapport * meilleur]
    return sortie


def filtrer_par_equipe(images, equipes, team):
    """`images` = {onglet: [PIL]}, `equipes` = {onglet: [1|2|None par image]}. Une image n'est gardée que si son équipe = `team`
    (jamais de vote entre équipes). Illisible : gardée seulement si aucune image n'a d'équipe lue (sinon écartée).
    `team` None -> tout, note « équipe de la run inconnue ». Retourne (images, notes)."""
    if team is None:
        return images, ["équipe de la run inconnue"]
    lues = [q for l in equipes.values() for q in l if q]
    sortie, notes = {}, []
    for o, ims in images.items():
        eq = equipes.get(o) or [None] * len(ims)
        sortie[o] = [im for im, q in zip(ims, eq) if (q == team if lues else True)]
    if not lues and any(images.values()):
        notes.append("équipe de la composition non lue")
    elif any(q is None for l in equipes.values() for q in l) and lues:
        notes.append("équipe de la composition non lue")
    return sortie, notes



def _lire_hors_composition(outils, cfg, autres, journal, ocr_debug, vid, toutes=None):
    """OCR rapide d'une image sur `hors_compo.pas` des images qui ne sont pas la composition ; écran reconnu -> OCR complet.
    Retourne [(ecran, texte)] (2 par type au plus ; `hors_compo.ocr_max` appels rapides au plus). Erreur d'OCR : image ignorée."""
    import ecrans_hors_compo as H
    h = cfg.get("hors_compo") or {}
    pas, maxi, langues = h.get("pas", 2), h.get("ocr_max", 120), h.get("langues", "jpn+eng")
    lus, vus, appels, vides, erreurs = [], {}, 0, 0, 0
    _lire_hors_composition.portraits = portraits = []   # un portrait par écran de stats lu, dans l'ordre (liaison chasseur -> carte, `portraits.py`)
    _lire_hors_composition.resume = resume = []        # diagnostic : (t, début du texte lu) de chaque image passée à l'OCR rapide
    forcer = 0                       # images lues malgré le pas : le panneau d'options des statues apparaît en fondu après la liste
    ids, k, kc, appels_compo = {str(p) for _, p in autres}, -1, -1, 0
    for t, png in (toutes or autres):
        est = toutes is None or str(png) in ids              # image « autre écran » ; les autres (classées composition) ne sont lues que juste après un écran reconnu
        k += 1 if est else 0
        kc += 0 if est else 1
        # popup `討伐支援` : le bouton jaune reste visible, l'image est classée composition → 1 image sur `compo_pas`, seul cet écran est gardé
        sonde = (not est and forcer <= 0 and h.get("compo_pas") and kc % h["compo_pas"] == 0 and appels_compo < h.get("compo_ocr_max", 12)
                 and sum(1 for e_, _ in lus if e_ == "subjugation") < (cfg["ecrans"].get("subjugation") or {}).get("lectures_max", 2))
        if appels >= maxi or (est and k % pas and forcer <= 0) or (not est and forcer <= 0 and not sonde):
            forcer -= 1
            continue
        appels_compo += 1 if sonde else 0
        forcer -= 1
        appels += 1
        try:
            rapide = outils.ocr(outils.reduire(png, h.get("largeur", 960)), langues, 11, 40)
            vides += 0 if rapide.strip() else 1
            resume.append((t, " | ".join(rapide.split())[:240]))
            ecran = H.detecter(rapide, cfg)
            if sonde and ecran != "subjugation":
                continue
            if ecran == "statues":
                forcer = h.get("suite_images", 3)
            plafond = (cfg["ecrans"].get(ecran) or {}).get("lectures_max", 2) if ecran else 2     # statues : le panneau d'options apparaît en fondu
            if not ecran or vus.get(ecran, 0) >= plafond:
                continue
            texte = outils.ocr(png, langues, 6, 120)
        except Exception as ex:                      # OCR trop lent / tesseract absent : on passe
            erreurs += 1
            if erreurs <= 3:
                journal(f"  hors composition t={t} : {str(ex)[:80]}")
            continue
        ecran = H.detecter(texte, cfg) or ecran
        vus[ecran] = vus.get(ecran, 0) + 1
        lus.append((ecran, texte))
        journal(f"  écran {ecran} lu à t={t} s")
        if ecran == "stats":
            try:
                import portraits as _P
                from PIL import Image as _Im
                with _Im.open(png) as im:
                    portraits.append(_P.decouper_portrait(im.convert("RGB"), cfg).copy())
            except Exception:
                portraits.append(None)
        try:
            zl = _lire_zones(outils, cfg, ecran, png, t, journal, texte)
            lus += zl
            if ocr_debug:
                for nom_z, txt_z in zl:
                    (Path(ocr_debug) / f"{vid}_hors-compo_{t}_{nom_z}.txt").write_text(txt_z, encoding="utf-8")
        except Exception as ex:                      # recadrage/OCR de zone : jamais bloquant
            journal(f"  zones {ecran} t={t} : {str(ex)[:80]}")
        if ocr_debug:
            from pathlib import Path
            Path(ocr_debug).mkdir(parents=True, exist_ok=True)
            (Path(ocr_debug) / f"{vid}_hors-compo_{t}_{ecran}.txt").write_text(texte, encoding="utf-8")
            try:                                          # image réduite (JPEG) pour caler les zones de lecture à distance
                from PIL import Image as _Im
                with _Im.open(png) as im:
                    im = im.convert("RGB")
                    im.thumbnail((1600, 900))
                    im.save(Path(ocr_debug) / f"{vid}_hors-compo_{t}_{ecran}.jpg", quality=80)
            except Exception:
                pass
    journal(f"  hors composition : {len(autres)} images, {appels} lues par l'OCR rapide ({vides} sans texte, {erreurs} erreurs), "
            f"écrans reconnus : {', '.join(e for e, _ in lus) or 'aucun'}")
    return lus


def _ocr_zone(outils, png, zone, langues, psm, blanc, seuils=(170, None, 140, 200), valide=None, vote=False, psms=None):
    """Texte d'une zone (fractions x, y, l, h) agrandie ×3 ; `blanc` : liste blanche tesseract. Essais : brut puis noir et blanc à
    plusieurs seuils ; le premier texte qui satisfait `valide` (regex) l'emporte, sinon le premier texte non vide (ou "")."""
    premier, valides = "", []
    for seuil in seuils:
        crop = outils.recadrer(png, zone, 3, seuil)
        for ps in (psms or (psm,)):                  # plusieurs modes de segmentation : psm 7 perd parfois le « 1 » initial (essai 15/11 : 19 lu 9)
            texte = outils.ocr(crop, langues, ps, 20, ["-c", f"tessedit_char_whitelist={blanc}"] if blanc else None).strip()
            if texte and (valide is None or re.fullmatch(valide, texte)):
                if not vote:
                    return texte
                valides.append(texte)
            premier = premier or texte
    if valides:                                     # vote : texte le plus fréquent (égalité : le plus long, un « 1 » fin est souvent perdu)
        return max(set(valides), key=lambda x: (valides.count(x), len(x)))
    return premier


def _lire_zones(outils, cfg, ecran, png, t, journal, texte=""):
    """Lectures par zone (SPEC v3, [À CONFIRMER] sur le PC : positions mesurées sur UNE vidéo JA 1920×1080). Retourne des lectures
    `("attributs_zone", "id: valeur" par ligne)` (fiche de SJW) ou `("statues_zone", json)` (grades, statue sélectionnée, options)."""
    if not hasattr(outils, "recadrer"):
        return []
    e = cfg["ecrans"]
    if ecran == "fiche_sjw" and e["fiche_sjw"].get("zones_attributs"):
        lignes = []
        for ident, zone in e["fiche_sjw"]["zones_attributs"].items():
            texte = _ocr_zone(outils, png, zone, "eng", 7, "0123456789,", valide=r"\d{1,3}(?:,\d{3})*|\d+", vote=True, psms=(7, 8, 13))
            lignes.append(f"{ident}: {texte}")
        journal(f"  fiche_sjw zones t={t} : " + " ; ".join(lignes))
        return [("attributs_zone", "\n".join(lignes))]
    z = e.get("statues", {}).get("zones")
    if ecran == "statues" and z:
        from PIL import Image
        with Image.open(png) as im:
            gris = im.convert("L")
            W, H = gris.size
            def moyenne(zone):
                x, y, l, h = zone
                box = gris.crop((int(x * W), int(y * H), int((x + l) * W), int((y + h) * H)))
                return sum(box.getdata()) / max(1, box.size[0] * box.size[1])
            lum = [moyenne(zn) for zn in z["selection"]]
        grades = []
        for zn in z["grades"]:
            g = _ocr_zone(outils, png, zn, "eng", 10, "EDCBAS", (None, 120, 180, 220), valide=r"[EDCBAS]", vote=True).strip()[:1]
            grades.append(g if g in list("EDCBAS") else None)
        reste = sorted(lum)[:-1]
        mediane = reste[len(reste) // 2]
        haut = max(range(len(lum)), key=lambda i: lum[i])
        selection = haut + 1 if lum[haut] >= z.get("seuil_selection", 80) and lum[haut] >= z.get("ratio_selection", 1.6) * max(mediane, 1) else None
        panneau = not texte or any(_n_ent in re.sub(r"\s+", "", texte) for _n_ent in e["statues"]["entete_options"]["ja"])     # panneau d'options visible ?
        options = [" ".join(_ocr_zone(outils, png, zn, e["statues"].get("langues", "jpn+eng"), 6, None, (None, 150)).split()) if panneau else "" for zn in z["options"]]
        og = [(_ocr_zone(outils, png, zn, "eng", 10, "EDCBAS", (None, 120, 180, 220), valide=r"[EDCBAS]", vote=True).strip()[:1] or None) if panneau else None for zn in z.get("options_grades", [])]
        effet = " ".join(_ocr_zone(outils, png, z["effet"], e["statues"].get("langues", "jpn+eng"), 6, None, (None, 150)).split()) if panneau and z.get("effet") else ""
        og = [g if g in list("EDCBAS") else None for g in og]
        journal(f"  statues zones t={t} : grades {grades}, sélection {selection}, options {list(zip(og, options))}")
        import json
        return [("statues_zone", json.dumps({"t": t, "grades": grades, "selection": selection, "options": options, "options_grades": og, "effet": effet}, ensure_ascii=False))]
    zs = e.get("subjugation", {}).get("zones")
    if ecran == "subjugation" and zs:
        from PIL import Image
        import json
        with Image.open(png) as im:
            gris = im.convert("L")
            W, H = gris.size
            def moyenne(zone):
                x, y, l, h = zone
                box = gris.crop((int(x * W), int(y * H), int((x + l) * W), int((y + h) * H)))
                return sum(box.getdata()) / max(1, box.size[0] * box.size[1])
            lum = [[round(moyenne(zn), 1) for zn in col] for col in zs["cases"]]
        cartes = [[" ".join(_ocr_zone(outils, png, zn, zs.get("langues", "jpn"), 6, None, (None, 150)).split()) for zn in col] for col in zs["cases"]]
        journal(f"  subjugation zones t={t} : luminosités {lum}, cartes {cartes}")
        return [("subjugation_zone", json.dumps({"t": t, "cartes": cartes, "lum": lum}, ensure_ascii=False))]
    return []


def _affiner_onglet(outils, cfg, chemin, onglet, temps, tmp):
    """Passe à `pas_tres_fin_s` (0,1 s) sur [min(temps) − marge, max(temps) + marge] : retourne les images (pleine taille) les plus
    stables de cet onglet (`choisir_stables`), ou None (échec, onglet absent : l'appelant garde le choix à 0,5 s)."""
    from PIL import Image
    e = cfg["extraction"]
    pas, marge = e["pas_tres_fin_s"], e.get("marge_tres_fin_s", 0.5)
    t0 = max(0, min(temps) - marge)
    try:
        trouvees = outils.images(chemin, [(t0, max(temps) + marge - t0 + pas, pas)], tmp, f"tf{onglet[:3]}")
        petites = []
        for t, png in trouvees:
            with Image.open(png) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((800, 800))
            petites.append((t, rgb))
        idx = choisir_stables(petites, cfg).get(onglet)
        if not idx:
            return None
        sortie = []
        for i in idx:
            with Image.open(trouvees[i][1]) as im:
                sortie.append(im.convert("RGB"))
        _affiner_onglet.temps = [round(float(trouvees[i][0]), 2) for i in idx]       # trace : instants des images gardées à 0,1 s
        return sortie
    except Exception:
        return None


def _affiner(outils, cfg, chemin, fenetre, tmp, journal):
    """Seconde extraction à `pas_fin_s` (0,5 s) dans la fenêtre de composition ± `marge_fin_s` ; garde par onglet les images
    les plus stables (`choisir_stables`). Échec ou onglet absent : retombe sur le choix à `pas_s`. Mêmes valeurs de retour
    que `choisir_images` ; d'abord les images (réduites pour l'analyse, rechargées en pleine taille pour les gardées)."""
    from PIL import Image
    e = cfg["extraction"]
    t0 = max(0, fenetre[0] - e.get("marge_fin_s", 1))
    t1 = fenetre[1] + e.get("marge_fin_s", 1)
    try:
        trouvees = outils.images(chemin, [(t0, t1 - t0 + e["pas_fin_s"], e["pas_fin_s"])], tmp, "fin")
        petites = []
        for t, png in trouvees:
            with Image.open(png) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((800, 800))
            petites.append((t, rgb))
        choix = choisir_stables(petites, cfg)
        sortie = {}
        _affiner.temps = {}
        for o, idx in choix.items():
            sortie[o] = None
            _affiner_onglet.temps = None
            if e.get("pas_tres_fin_s"):        # essai du 15/11 : onglet « artefacts » capté seulement en fondu à 0,5 s -> passe à 0,1 s
                sortie[o] = _affiner_onglet(outils, cfg, chemin, o, [trouvees[i][0] for i in idx], tmp)
            _affiner.temps[o] = {"pas_0_5": [round(float(trouvees[i][0]), 2) for i in idx], "pas_0_1": getattr(_affiner_onglet, "temps", None) if sortie[o] else None}
            if not sortie[o]:
                sortie[o] = []
                for i in idx:
                    with Image.open(trouvees[i][1]) as im:
                        sortie[o].append(im.convert("RGB"))
        journal(f"  composition : affinage à {e['pas_fin_s']} s, {len(trouvees)} images, onglets : "
                f"{', '.join(f'{o} ×{len(l)}' for o, l in sortie.items()) or 'aucun'}")
        return sortie, fenetre
    except Exception as ex:
        journal(f"  composition : affinage impossible ({str(ex)[:100]}), choix à {e['pas_s']} s conservé")
        return None, fenetre


def _positions_portraits(images, ecrans, ctx, cfg, journal):
    """[("stats_position", json)] : pour chaque écran de stats lu, position (1..3) de la carte de chasseur dont l'illustration
    est la même (`portraits.position_portrait`), ou None. Jamais bloquant."""
    ports = getattr(_lire_hors_composition, "portraits", None) or []
    if not ports or not any(e == "stats" for e, _ in ecrans):
        return []
    try:
        import portraits as P
        cle = ctx.get("mode")
        pers = ((cfg.get("zones") or {}).get(cle) or {}).get("personnages") or {}
        zones = [pers[f"hunter_{i}"]["hunter_face"] for i in (1, 2, 3) if f"hunter_{i}" in pers and "hunter_face" in pers[f"hunter_{i}"]]
        base = (images.get("personnages") or [])[:3]
        if not zones or not base:
            return []
        sortie = []
        for pt in ports:
            if pt is None:
                sortie.append(None)
                continue
            total = [0] * len(zones)
            for im in base:
                cartes = P.cartes_par_position(im, pers, cfg)          # 06/12 : zone `carte` exacte si définie (GB)
                total = [x + y for x, y in zip(total, P.notes_cartes(pt, [cartes[i] for i in sorted(cartes)][:len(zones)]))]
            idx = P.choisir(total, cfg)
            sortie.append(idx + 1 if idx is not None else None)
            journal(f"  portrait de stats -> carte {sortie[-1] or '?'} (correspondances {total})")
        return [("stats_position", json.dumps(sortie))]
    except Exception as ex:
        journal(f"  portraits : {str(ex)[:80]}")
        return []


MODES_AUTO = ("poc", "gb")       # BOT : zones déjà calibrées


def sauver_images_auto(racine, mode, vid, images, t, cfg, journal=None):
    """SPEC v5 §5 : enregistre les images de composition extraites des vidéos du top 10 dans
    `docs/essais/composition/auto/<mode>/<video_id>_<onglet>_<t>.png` : 1 par onglet (la plus grande), jamais écrasée. La discussion 2
    y définit les zones des onglets POC 2-5, HOTM et GB. Réduit à `extraction.auto_largeur_max` px de large (défaut 1920) et plafonné à
    `extraction.auto_max_par_onglet` images par (mode, onglet) (défaut 3, poids du dépôt). Retourne les chemins écrits."""
    e = cfg.get("extraction") or {}
    if mode not in MODES_AUTO or not e.get("sauver_auto", True):
        return []
    dossier = Path(racine) / "docs" / "essais" / "composition" / "auto" / mode
    ecrits = []
    for onglet, ims in sorted((images or {}).items()):
        if not ims or list(dossier.glob(f"{vid}_{onglet}_*.png")) or len(list(dossier.glob(f"*_{onglet}_*.png"))) >= e.get("auto_max_par_onglet", 3):
            continue
        im = max(ims, key=lambda i: i.size[0] * i.size[1]).convert("RGB")
        lmax = e.get("auto_largeur_max", 1920)
        if im.size[0] > lmax:
            im = im.resize((lmax, round(im.size[1] * lmax / im.size[0])))
        dossier.mkdir(parents=True, exist_ok=True)
        f = dossier / f"{vid}_{onglet}_{int(t[0]) if t else 0}.png"
        im.save(f, optimize=True)
        ecrits.append(f)
    if ecrits and journal:
        journal(f"  composition {vid} : {len(ecrits)} image(s) gardée(s) dans docs/essais/composition/auto/{mode}/")
    return ecrits


def info_video(chemin):
    """Trace du fichier téléchargé (nom, taille en Mo, largeur × hauteur) : une qualité plus basse explique une reconnaissance moins bonne."""
    info = {"fichier": Path(chemin).name}
    try:
        info["mo"] = round(Path(chemin).stat().st_size / 1e6, 1)
        import cv2
        cap = cv2.VideoCapture(str(chemin))
        info["taille"] = f"{int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}"
        cap.release()
    except Exception:                                   # trace seulement : jamais d'échec du build
        pass
    return info


def fournisseur_pc(outils, cfg, journal=None, ocr_debug=None):
    """Fournisseur d'images pour `builds.calculer(fournisseur=…)` : télécharge chaque vidéo une fois (`outils.telecharger`),
    extrait 1 image / `pas_s` s de 0 à `t_result` (`outils.images`), garde les images de l'écran de composition. Retourne
    `ctx -> ({onglet: [images]}, {"t_composition": [t0, t1], "erreur": texte | None, "ecrans": [(ecran, texte)]})`.
    v3 : les images qui ne sont PAS la composition passent par un OCR rapide (image réduite) ; un écran hors composition
    reconnu (`ecrans_hors_compo.detecter`) est relu en entier, 2 lectures au plus par type. `ocr_debug` : dossier où
    écrire les textes lus (diagnostic, `--garder-ocr`)."""
    from PIL import Image
    journal = journal or (lambda m: None)
    e = cfg["extraction"]
    cache, traces, equipes = {}, {}, {}

    def lire(ctx):
        vid, t_fin = ctx["video_id"], ctx.get("t_result")
        fin = min(int(t_fin) if t_fin else e["fenetre_max_s"], e["fenetre_max_s"])
        debut = min(int(ctx.get("t_debut") or 0), max(fin - 1, 0))      # run 2 d'une même vidéo : on repart du résultat de la run 1
        cle = (vid, debut, fin)
        if cle not in cache:
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    journal(f"  composition {vid} : téléchargement…")
                    chemin = outils.telecharger(vid, tmp)
                    video_info = info_video(chemin)
                    images_t, autres, toutes = [], [], []
                    for t, png in outils.images(chemin, [(debut, fin - debut, e["pas_s"])], tmp, "c"):
                        with Image.open(png) as im:
                            rgb = im.convert("RGB")
                        images_t.append((t, rgb))
                        toutes.append((t, png))
                        if not analyser_image(rgb, cfg):
                            autres.append((t, png))
                    ecrans = _lire_hors_composition(outils, cfg, autres, journal, ocr_debug, vid, toutes)
                    cache[cle] = (*choisir_images(images_t, cfg), None, ecrans)
                    d = choisir_images.diagnostic
                    apres = e.get("fenetre_apres_s", 0)
                    if not cache[cle][0] and apres and ctx.get("apres_resultat") and t_fin:
                        # 06/12 : composition non vue avant le résultat (1er passage GB 2026-12-03 : 11 vidéos sur 14) : certains joueurs
                        # la montrent après le combat. Seulement si aucune run ne suit dans la vidéo (sinon ce serait la composition suivante).
                        suite = []
                        for t, png in outils.images(chemin, [(int(t_fin), apres, e["pas_s"])], tmp, "a"):
                            with Image.open(png) as im:
                                suite.append((t, im.convert("RGB")))
                        trouve = choisir_images(suite, cfg)
                        if trouve[0]:
                            journal(f"  composition {vid} : trouvée APRÈS le résultat ({', '.join(trouve[0])})")
                            cache[cle] = (*trouve, None, ecrans)
                            images_t = images_t + suite
                            d = {**d, "apres_resultat": choisir_images.diagnostic.get("vues") or {}}
                        else:
                            images_t = images_t + suite
                    _affiner.temps = {}
                    traces[cle] = {"video": video_info, "fenetre_s": [debut, fin], "images": d["images"], "vues": d["vues"], "retenues": d["retenues"], "blancs_max": d["blancs_max"]}
                    if "apres_resultat" in d:
                        traces[cle]["apres_resultat"] = d["apres_resultat"]
                    if e.get("pas_fin_s") and cache[cle][1]:
                        fin, fenetre = _affiner(outils, cfg, chemin, cache[cle][1], tmp, journal)
                        if fin:                                  # onglet absent à 0,5 s : on garde le choix à pas_s
                            cache[cle] = ({**cache[cle][0], **fin}, fenetre, None, ecrans)
                            traces[cle]["affinage"] = dict(getattr(_affiner, "temps", {}) or {})
                    if ctx.get("mode") == "poc" and (cfg.get("zones") or {}).get("poc"):       # v10 : fondus écartés, équipe lue par image
                        cache[cle] = (ecarter_fondus(cache[cle][0], cfg), *cache[cle][1:])
                        if hasattr(outils, "ocr") and hasattr(outils, "recadrer"):
                            equipes[cle] = {o: [lire_equipe(outils, im, cfg, o) for im in ims] for o, ims in cache[cle][0].items()}
                            journal(f"  composition {vid} : équipes lues {json.dumps(equipes[cle])}")
                    ecrans.extend(_positions_portraits(cache[cle][0], ecrans, ctx, cfg, journal))
                    if not cache[cle][0]:                # v12 : composition non filmée -> 5 images les plus proches, pour contrôle par la discussion 2
                        try:
                            from donnees import RACINE
                            sauver_non_vu(RACINE, ctx.get("mode"), vid, images_t, cfg, journal)
                        except OSError:
                            pass
                    try:         # v5 : images gardées pour que la discussion 2 définisse les zones (échec sans conséquence)
                        from donnees import RACINE
                        mode_auto = ctx.get("mode")
                        sauver_images_auto(RACINE, mode_auto, vid, cache[cle][0], cache[cle][1], cfg, journal)
                    except OSError:
                        pass
                    if ocr_debug:                    # diagnostic (--garder-ocr) : images de composition retenues, pour définir les zones des onglets
                        Path(ocr_debug).mkdir(parents=True, exist_ok=True)
                        for onglet, ims in cache[cle][0].items():
                            for k, im in enumerate(ims):
                                im = im.copy()
                                im.thumbnail((1600, 900))
                                im.save(Path(ocr_debug) / f"{vid}_compo_{onglet}_{k}.jpg", quality=85)
                    journal(f"  composition {vid} : {d['images']} images, écran vu sur {d['ecran']}, onglet douteux sur {d['onglet_douteux']}, "
                            f"onglets : {', '.join(f'{o} ×{len(l)}' for o, l in cache[cle][0].items()) or 'aucun'}")
                    journal(f"  composition {vid} : trace {json.dumps(traces[cle], ensure_ascii=False)}")
            except Exception as ex:                      # 429, ffmpeg, vidéo privée : build `pas_de_build`, raison notée
                cache[cle] = ({}, None, str(ex)[:160], [])
        images, t, err, ecrans = cache[cle]
        notes = []
        if cle in equipes:                               # v10 : seules les images de l'équipe de la run servent au build
            images, notes = filtrer_par_equipe(images, equipes[cle], ctx.get("team"))
        if images and (traces.get(cle) or {}).get("apres_resultat") is not None:
            notes = list(notes) + ["composition filmée après le résultat"]
        return images, {"t_composition": t, "erreur": err, "ecrans": ecrans, "ocr_resume": list(getattr(_lire_hors_composition, "resume", [])),
                        "trace_images": traces.get(cle), "notes": notes}
    return lire
