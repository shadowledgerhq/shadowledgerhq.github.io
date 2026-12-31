"""Lecture des images du passage PC (OCR, zones, écran de palier, Results GB) — extrait de pc.py (scission), comportement inchangé.
Les noms restent ré-exportés par `pc` (les tests et `traiter_images` les appellent par là)."""
import re
import shutil
import time
from pathlib import Path

import bandes_noires
import chrono_gabarits
import hud_bot
import format_large
import elements
import elements_hud
import hunters_results
import libelles_inconnus
import ocr_ecrans
import poc_palier
from donnees import RACINE
from semaine import id_semaine, parse_iso

class OcrTropLent(Exception):
    """tesseract a dépassé son délai sur une image : l'image est ignorée, le passage continue."""



SOURCES_RESULTATS = ("debut-fin", "video-complete")


def _elements_hud(png, config, lectures):
    """v31 : couleur des losanges d'élément du panneau d'équipe, attachée (`detail.elements_hud`) aux lectures de HUD de l'image."""
    cfg = (config or {}).get("elements_hud")
    cibles = [l for l in lectures if (l.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")]
    if cfg and cibles:
        els = elements_hud.lire_losanges(png, cfg)
        for l in cibles:
            l["detail"]["elements_hud"] = els


def _chasseurs_results(png, texte, config, meta, lectures):
    """v31 : identité des chasseurs par les portraits des 6 lignes du Results (banque `data/icons/hunters_results`) -> `detail.hunter_ids`
    + note « chasseurs reconnus : n/6 ». Apprend la banque quand un build `sûr` de la même run donne l'identité. Banque vide : rien."""
    cibles = [l for l in lectures if _est_results_gb(l) and l.get("score") is not None]
    if not cibles:
        return
    try:
        from PIL import Image
        with Image.open(png) as im:
            img = im.convert("RGB").copy()
        if img.height > img.width * 1.25:       # 25/12 (Zefir) : Short vertical, jeu 16:9 au centre
            bande = round(img.width * 9 / 16)
            haut = (img.height - bande) // 2
            img = img.crop((0, haut, img.width, haut + bande)).resize((1920, 1080))
        # 31/12 (PorrwaRXq58) : bandes noires ou écran large : portraits cherchés dans le jeu recadré (collé à gauche, décalage d'encoche essayé) ; mêmes
        # seuils et 2 chasseurs concordants exigés, rien n'est deviné. Jamais d'apprentissage sur une image recadrée.
        recadre = bool(bandes_noires.cadre_utile(img)) or format_large.est_large(*img.size)
        vues = hunters_results.vues_recadrees(img) if recadre else [img]
        succ = ocr_ecrans.mise_en_page_results(texte, config) == "successeur"
        week = id_semaine(parse_iso(meta["published_at"]))
        builds = elements.charger_builds(RACINE / "data", week)
        ids_b = elements.ids_du_build(builds, {"mode": "gb", "video_id": meta["video_id"], "t": cibles[0].get("t")})
        if ids_b and not recadre:
            import portraits
            hunters_results.apprendre(RACINE, ids_b, hunters_results.decouper(img, hunters_results.zones_portraits(config, succ)),
                                      portraits.charger_cartes(RACINE / "data" / "icons"), config)
        ids, n = None, 0
        for vue in vues:
            ids, n = hunters_results.lire(vue, config, RACINE, succ)
            if ids and n:
                break
    except Exception:
        return
    if ids and n:
        for l in cibles:
            l["detail"]["hunter_ids"] = [i for i in ids if i]
            l["notes"].append(f"chasseurs reconnus : {n}/6")


def _est_results_gb(l):
    return l["mode"] == "gb" and l["score_source"] in SOURCES_RESULTATS and (l.get("detail") or {}).get("ecran") != "combat"



MARQUEURS_ECRAN = ("contribution", "goal progress", "rank score", "results", "phase 1", "phase1", "play time", "進行時間", "rage count", "personal record", "final score", "hunter rank",
                   "your points have been registered", "warning", "합산", "증명", "클리어", "이번", "플레이어 스코어", "계승자")


_ECRITURES = (("ru", "\u0400", "\u04ff"), ("ko", "\uac00", "\ud7a3"), ("ja", "\u3040", "\u30ff"), ("th", "\u0e00", "\u0e7f"),
              ("zh", "\u4e00", "\u9fff"))


def langue_video(meta):
    """06/12 : langue de la vidéo (« es », « ru »…) : langue YouTube déclarée, sinon écriture du titre (cyrillique -> ru, hangul -> ko,
    kana -> ja, thaï -> th, idéogrammes seuls -> zh). None si inconnue. Une langue déclarée n'est jamais remplacée par le titre."""
    lang = (meta.get("lang") or "").lower().replace("_", "-").split("-")[0]
    if lang and lang not in ("und", "zxx", "mul"):
        return lang
    titre = meta.get("title") or ""
    for code, debut, fin in _ECRITURES:
        if any(debut <= c <= fin for c in titre):
            return code
    return None


def langues_ocr(meta, cfg):
    """Langues tesseract selon les modes de la vidéo (`images.ocr_langues_mode`) : BOT et GB = client anglais,
    POC et HOTM = coréen (SPEC §3.1). Mode inconnu : `images.ocr_langues`. Moins de langues = OCR plus rapide."""
    par_mode, langs = cfg.get("ocr_langues_mode", {}), []
    for m in meta.get("mode_guess", []):
        for l in par_mode.get(m, cfg["ocr_langues"]).split("+"):
            if l not in langs:
                langs.append(l)
    for l in (cfg.get("ocr_langues_video") or {}).get(langue_video(meta) or "", "").split("+"):     # ex. vidéo coréenne : + kor
        if l and l not in langs and ("gb" in meta.get("mode_guess", []) or "bot" in meta.get("mode_guess", [])):   # v26 : RESULT BOT japonais
            langs.append(l)
    # 24/12 (WERAD 3a8eTdCS2YY : titre anglais -> langue « en », client coréen, écran RESULT jamais reconnu) : langue du client par chaîne
    for l in (cfg.get("ocr_langues_chaines") or {}).get(meta.get("channel_id") or "", "").split("+"):
        if l and l not in langs:
            langs.append(l)
    return "+".join(langs) or cfg["ocr_langues"]


def ressemble_ecran(texte):
    bas = ocr_ecrans.normaliser(texte).lower()
    return (any(m in bas for m in MARQUEURS_ECRAN) or "phase1" in ocr_ecrans.compact(texte) or ("points" in bas and "boss rage" in bas)
            or ocr_ecrans.langue_hud(texte) is not None      # v37 : HUD du combat GB dans toute langue de `config.gb.libelles` (ko : POINT + 보스 격노 횟수)
            or ocr_ecrans.langue_results(texte) is not None)  # 06/12 (dBlrS78-zmA) : Results en russe, espagnol… écarté par le filtre rapide du tri 4


def _ocr_image(outils, png, langs, cfg, st, complet=False, collecte=False):
    """Texte d'une image ; "" si elle ne ressemble pas à un écran RESULT ou si tesseract est trop lent.
    `complet` : OCR complet sans filtre rapide (tri 3 : toutes les images des 10 premières et 30 dernières secondes)."""
    try:
        if cfg.get("ocr_rapide", True) and not complet:
            petit = outils.reduire(png, cfg.get("ocr_largeur_rapide", 960))
            rapide = outils.ocr(petit, langs, cfg.get("ocr_psm_rapide", 11), cfg.get("ocr_timeout_rapide_s", 40))
            Path(petit).unlink(missing_ok=True)
            st["rapide_rejete"] = rapide      # diagnostic (--garder-ocr) : texte de l'image écartée par le filtre rapide
            if not ressemble_ecran(rapide) and not (collecte and libelles_inconnus.ressemble_score(rapide)):
                return ""                      # v24 : `collecte` laisse passer un écran de score à libellés inconnus (autre langue)
        st["candidates"] += 1
        largeur = cfg.get("ocr_largeur_complet")
        taille = outils.dimensions(png) if largeur else None
        cible = outils.reduire(png, largeur) if taille and taille[0] > largeur else png      # 1080p : OCR de l'image entière réduite
        texte = outils.ocr(cible, langs, 6, cfg.get("ocr_timeout_s", 90))
        if cible is not png:
            Path(cible).unlink(missing_ok=True)
        return texte
    except OcrTropLent:
        st["lentes"] += 1
        return ""


ZONES_TEXTE = {"boss", "g1_dmg", "g2_dmg", "time_left"}     # zones lues sans liste de caractères (texte ou lettres)


def _zones_etroites(zones, k):
    """Zones 16:9 (fractions x, y, largeur, hauteur) recalées pour une image un peu plus haute (`k` = rapport / (16/9) < 1)."""
    return {nom: [z[0], z[1] * k if z[0] < 0.3 else 1 - (1 - z[1]) * k, z[2], z[3] * k] if isinstance(z, list) and len(z) == 4 else z
            for nom, z in zones.items()}


def _bande_centrale(png):
    """PNG 1920x1080 de la bande 16:9 centrale d'une image verticale, ou None (OpenCV absent, image illisible)."""
    try:
        import cv2
    except ImportError:
        return None
    img = cv2.imread(str(png))
    if img is None:
        return None
    h, w = img.shape[:2]
    bande = round(w * 9 / 16)
    haut = (h - bande) // 2
    sortie = f"{png}.centre.png"
    cv2.imwrite(sortie, cv2.resize(img[haut:haut + bande], (1920, 1080), interpolation=cv2.INTER_CUBIC))
    return sortie


def lire_zones_results(outils, png, config, type_ecran="gb_results", texte=None, langues=None):
    """v13-v15 : écran Results (reconnu, même en animation) ou Personal Record du salon : lecture de zones ciblées,
    recadrées et agrandies, en FRACTIONS de l'image, jamais en pixels (`config.gb.zones` pour le Results : boss,
    `Player's Score`, `Hunter Rank` 1 à 6, `Final Score`, `Rage Count`, `Play Time` ; `config.gb.zones_record` pour le
    Personal Record). Une zone couvre toute la case du champ. Format différent de 16:9 (Short vertical, 4:3, bandes
    noires) : zones non appliquées (`format_ok: False`). Retourne {nom: texte lu} ; "" si illisible."""
    gb_cfg, cfg = config.get("gb") or {}, config["pc"]["images"]
    zones = dict(gb_cfg.get({"gb_record": "zones_record", "gb_combat_incertain": "zones_hud"}.get(type_ecran, "zones"), {}))
    layout = ocr_ecrans.mise_en_page_results(texte, config) if type_ecran in RESULTATS_TYPES and texte else "standard"
    if layout == "successeur":      # ligne « Successor Score » : Hunter Rank décalés, valeur du successeur lue à part
        zones.update({k: v for k, v in (gb_cfg.get("zones_successeur") or {}).items() if isinstance(v, list)})
    taille = outils.dimensions(png)
    ratio = taille[0] / taille[1] if taille and taille[1] else None
    if ratio and ratio < 0.8 and type_ecran in RESULTATS_TYPES:
        # 25/12 (Zefir NegKacCDl98, Short 1080x1920) : le jeu 16:9 est au centre, le haut et le bas sont la vidéo floutée (pas des
        # bandes noires) : la bande centrale est découpée, agrandie en 1920x1080 et lue comme un Results normal
        recadre = _bande_centrale(png)
        if recadre:
            try:
                return lire_zones_results(outils, recadre, config, type_ecran, texte, langues)
            finally:
                Path(recadre).unlink(missing_ok=True)
    if ratio and 1.70 <= ratio < 16 / 9 - gb_cfg.get("format_tolerance", 0.02) and type_ecran in RESULTATS_TYPES:
        # 24/12 (mTG81dHwgjM, 1256x720) : un peu moins large que 16:9, l'interface est mise à l'échelle sur la LARGEUR : colonne de
        # gauche ancrée en haut, bloc Final Score / Rage Count ancré en bas
        zones = _zones_etroites(zones, ratio / (16 / 9))
        sortie = {"format_ok": True, "_layout": layout}
        sortie.update(_lire_zones(outils, png, zones, config, langues))
        _gabarits(sortie, png, config, type_ecran, layout, zones=zones)
        return sortie
    if taille and taille[1] and abs(taille[0] / taille[1] - 16 / 9) > gb_cfg.get("format_tolerance", 0.02):
        # 21/12 : téléphone (image plus large que 16:9) : zones recalées sur l'image (`format_large`) ; autre format : comme avant
        std = {k: v for k, v in (gb_cfg.get("zones") or {}).items() if isinstance(v, list)}
        suc = {**std, **{k: v for k, v in (gb_cfg.get("zones_successeur") or {}).items() if isinstance(v, list)}}
        larges = format_large.zones_larges(png, std, suc, layout) if type_ecran in RESULTATS_TYPES else None
        if larges is None:
            return {"format_ok": False}
        layout, zones = larges
        sortie = {"format_ok": True, "_layout": layout, "_large": True}
        sortie.update(_lire_zones(outils, png, zones, config, langues))
        _gabarits(sortie, png, config, type_ecran, layout, zones=zones)
        return sortie
    sortie = {"format_ok": True, "_layout": layout}       # 06/12 : mise en page transmise (`_appliquer_zones` : ligne Successor comptée)
    cadre = bandes_noires.cadre_utile(png)                 # 06/12 (G800ZYLetno, JypGHz1DBZg) : jeu filmé avec bandes noires haut/bas
    if not cadre:
        sortie.update(_lire_zones(outils, png, zones, config, langues))
        _gabarits(sortie, png, config, type_ecran, layout)
        return sortie
    # bandes noires : deux recalages possibles (interface collée aux bords ou centrée), le plus cohérent est gardé
    essais = []
    for mode in ("bords", "centre"):
        lu = _lire_zones(outils, png, {nom: bandes_noires.recaler(z, cadre, nom, mode) if isinstance(z, list) else z
                                       for nom, z in zones.items()}, config, langues)
        essais.append((_qualite_zones(lu, layout, config), mode, lu))
    _, mode, lu = max(essais, key=lambda e: e[0])
    sortie.update(lu, _cadre=list(cadre), _mode_cadre=mode)
    _gabarits(sortie, png, config, type_ecran, layout, cadre, mode)
    return sortie


def _gabarits(sortie, png, config, type_ecran, layout, cadre=None, mode="bords", zones=None):
    """06/12 : chiffres du Results GB relus par les gabarits de la police du jeu (`chiffres_gb`) -> `sortie["_gabarits"]`
    {champ: [valeurs candidates]}. Candidats seulement : retenus par la somme exacte à la fusion (`ecrans.final_par_candidats`)."""
    if type_ecran not in RESULTATS_TYPES or not ((config.get("gb") or {}).get("gabarits_chiffres", True)):
        return
    try:
        import chiffres_gb
        cand = chiffres_gb.candidats_image(png, config, layout == "successeur", cadre, mode, zones=zones)
    except Exception:
        cand = {}
    if cand:
        sortie["_gabarits"] = cand
    try:
        rc = chiffres_gb.candidat_rage_count(png, config, cadre, mode, zones=zones)       # 09/12 : Rage Count court, lu par gabarits (tesseract le perd)
    except Exception:
        rc = None
    if rc is not None:
        sortie["_rage_gabarits"] = rc


def _lire_zones(outils, png, zones, config, langues):
    """{nom: texte retenu} de chaque zone (plusieurs prétraitements puis vote)."""
    cfg = config["pc"]["images"]
    zocr = (config.get("gb") or {}).get("zones_ocr") or {}
    variantes = zocr.get("variantes") or [{"echelle": 3, "seuil": None}]
    sortie = {}
    for nom, zone in zones.items():
        if not isinstance(zone, list):
            continue
        textes = []
        # v38 : les compteurs (un « 1 » étroit se perd selon l'échelle) sont lus sous plus de prétraitements (`variantes_compteurs`)
        for v in (zocr.get("variantes_compteurs") or variantes) if nom in ocr_ecrans.ZONES_COMPTEURS else variantes:          # plusieurs prétraitements (seuil / agrandissement) puis vote : un chiffre mal lu est écarté
            try:
                petit = outils.recadrer(png, zone, v.get("echelle", 3), v.get("seuil"))
                chiffres = None if nom in ZONES_TEXTE else ["-c", "tessedit_char_whitelist=0123456789,.:"]
                textes.append(outils.ocr(petit, (langues or "eng") if nom in ZONES_TEXTE else "eng", 7,
                                         cfg.get("ocr_timeout_rapide_s", 40), chiffres))
                Path(petit).unlink(missing_ok=True)
            except (OcrTropLent, RuntimeError):
                textes.append("")
        sortie[nom] = ocr_ecrans.consensus_zone(nom, textes, config)
    return sortie


def _qualite_zones(lu, layout, config):
    """(somme Player + Successor + Hunter Rank = Final Score, zones au format valide, chiffres lus) : sert à choisir le recalage
    des zones d'une image à bandes noires. Un nombre tronqué (chiffres de tête hors zone) a moins de chiffres."""
    import ecrans
    z = ocr_ecrans.interpreter_zones(lu, config)
    succ = ocr_ecrans._nombre_zone(lu.get("successeur")) if layout == "successeur" else 0
    ok = ecrans.controle_gb_results(z["player_score"], z["hunter_ranks"], z["final_score"], succ, layout == "successeur")[0]
    valides = sum(1 for nom, t in lu.items() if ocr_ecrans.zone_valide(nom, t, config))
    chiffres = 0
    for t in lu.values():
        m = re.search(r"\d[\d.,]*", t) if isinstance(t, str) else None
        chiffres += len(re.sub(r"\D", "", m.group(0))) if m else 0
    return (ok, valides, chiffres)


def zone_armes_bot(png, config):
    """v26 : écran RESULT du BOT (16:9) -> True si les 2 cases de gauche du bandeau (`config.bot.zone_armes_sjw`) sont vides
    (SJW absent), False si une icône s'y trouve, None si l'image est illisible ou d'un autre format (jamais une preuve)."""
    try:
        from PIL import Image
        import regles_deduites
        with Image.open(png) as im:
            im = im.convert("RGB")
        if abs(im.size[0] / im.size[1] - 16 / 9) > 0.02:
            return None
        return regles_deduites.zone_vide(im, (config.get("bot") or {}).get("zone_armes_sjw"))
    except (OSError, ImportError, ZeroDivisionError):
        return None


def _bot_texte_complet(texte, config):
    """v27 : le texte de l'image entière donne déjà phases, chrono du bandeau et temps de jeu (chemin v26) : pas de lecture par zone.
    21/12 : `Play Time` lu mais bandeau non lu (client anglais : XA92VSDkb7w, rBjpPz-vxUs, 9HA0Wl0BOmY…) était pris pour « complet » : les
    zones n'étaient jamais lues et la vidéo restait « écran BOT illisible » pour toujours."""
    e = ocr_ecrans.lire_bot(ocr_ecrans.normaliser(texte), config)
    return bool(not e.get("via_zones") and e.get("phases") and e.get("chrono") is not None and e.get("play_time") is not None)


def recadrer_bot(png, zone, echelle, canal, seuil, sortie):
    """v27 : zone de l'image (fractions x, y, largeur, hauteur) agrandie, en niveaux de gris selon `canal` (`cyan` = min(G, B) : blanc et
    cyan restent clairs, décors violets/rouges s'éteignent ; `max` ; `gris` ; `masque_cyan` : seuls les pixels très cyan, pour la dernière phase), noir sur blanc ; avec `seuil` : binarisée. PIL + numpy
    (installés avec opencv). Écrit `sortie` ; retourne False si PIL/numpy manquent."""
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return False
    with Image.open(png) as im:
        im = im.convert("RGB")
    w, h = im.size
    x, y, l, hh = zone
    c = im.crop((int(x * w), int(y * h), int((x + l) * w), int((y + hh) * h)))
    c = c.resize((max(1, int(c.size[0] * echelle)), max(1, int(c.size[1] * echelle))), Image.LANCZOS)
    a = np.asarray(c).astype(int)
    if canal == "masque_cyan":          # dernière phase : chiffres cyan lumineux sur décor ; pixels très cyan (G, B ≫ R) en noir, le reste blanc
        r, gr, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
        out = np.where((np.minimum(gr, b) - r > 60) & (np.minimum(gr, b) > 120), 0, 255)
    else:
        g = {"cyan": np.minimum(a[:, :, 1], a[:, :, 2]), "max": a.max(axis=2)}.get(canal)
        if g is None:
            g = np.asarray(c.convert("L")).astype(int)
        out = np.where(g > seuil, 0, 255) if seuil else 255 - g
    Image.fromarray(out.astype(np.uint8)).save(sortie)
    return True


def lire_zones_bot(outils, png, config):
    """v27 (SPEC §3.1) : lecture PAR ZONE de l'écran RESULT du BOT (16:9) : une zone par ligne de phase et la zone du temps de
    jeu, chacune sous plusieurs prétraitements puis votée (`ocr_ecrans.zones_bot_lues`). Retourne {"phases": [...],
    "temps_jeu": entier | None} ; None si l'image n'est pas en 16:9 ou si PIL manque (jamais une preuve)."""
    cfg = (config.get("bot") or {}).get("zones_lecture")
    if not cfg:
        return None
    gab = chrono_gabarits.lire_image(png, config) or {}      # 21/12 : gabarits de chiffres (tous formats) ; leurs lectures s'ajoutent au vote
    z = gab.get("zones") or {}
    taille = outils.dimensions(png)
    if not z and (not taille or not taille[1] or abs(taille[0] / taille[1] - 16 / 9) > 0.02):
        return None
    zones_phases, zone_temps = z.get("phases") or cfg.get("phases", []), z.get("temps_jeu") or cfg.get("temps_jeu")
    delai = config["pc"]["images"].get("ocr_timeout_rapide_s", 40)
    chiffres = ["-c", "tessedit_char_whitelist=0123456789,.:"]
    tmp = Path(png).with_name(Path(png).stem + "_bz.png")

    def lire(zone, echelle, variantes):
        textes = []
        for v in variantes:
            try:
                if not recadrer_bot(png, zone, v.get("echelle", echelle), v.get("canal", "gris"), v.get("seuil"), tmp):
                    return None
                textes.append(outils.ocr(tmp, "eng", 7, delai, chiffres))
            except (OcrTropLent, RuntimeError):
                textes.append("")
            except OSError:
                return None            # image illisible : jamais une preuve
        return textes

    try:
        phases = [lire(zp, cfg.get("echelle_phases", 3), cfg.get("variantes_phases", [])) for zp in zones_phases]
        temps = lire(zone_temps, cfg.get("echelle_temps_jeu", 2.5), cfg.get("variantes_temps_jeu", [])) if zone_temps else []
    finally:
        tmp.unlink(missing_ok=True)
    if any(p is None for p in phases) or temps is None:
        return None
    phases = [g + t for g, t in zip(gab.get("phases") or [[]] * len(phases), phases)]
    return ocr_ecrans.zones_bot_lues(phases, (gab.get("temps_jeu") or []) + temps, config, gab.get("bandeau"))


RESULTATS_TYPES = ("gb_results", "gb_results_partiel")
ZONES_TYPES = RESULTATS_TYPES + ("gb_record", "gb_combat_incertain")


GARDER_VIDE = set()      # v54 : vidéos de `pc.diagnostic_auto` : les images dont l'OCR est VIDE sont gardées aussi (cause des écrans manqués)


ARCHIVE_RESULTATS = set()   # 10/12 : vidéos dont SEULS les écrans Results/record GB sont archivés (pc.archive_results), pour relire hors ligne


TYPES_ARCHIVES = ZONES_TYPES + ("bot", "poc_palier", "hud_bot")      # 21/12 : BOT et POC archivés aussi (aucune image : 0 correction possible hors ligne)


def _garder(ocr_debug, vid, etiquette, t, texte, png, type_lu=None):
    """Diagnostic (--garder-ocr) : texte lu + image ; le type d'écran reconnu est ajouté au nom du fichier. `type_lu` : type reconnu par la
    lecture par zone (BOT à texte illisible), sinon celui du texte."""
    if not ocr_debug or not (texte or vid in GARDER_VIDE):
        return
    texte = texte or ""
    type_ecran = ocr_ecrans.detecter(texte) or type_lu
    if vid in ARCHIVE_RESULTATS and type_ecran not in TYPES_ARCHIVES:      # archivage permanent : écrans de score seulement
        return
    base = Path(ocr_debug) / f"{vid}_{etiquette}_{t}{'_' + type_ecran if type_ecran else ''}"
    Path(ocr_debug).mkdir(parents=True, exist_ok=True)
    base.with_suffix(".txt").write_text(texte, encoding="utf-8")
    try:
        shutil.copyfile(png, base.with_suffix(".png"))
    except OSError:
        pass


def palier_confirme(lectures, images_min=2):
    """v40 : vrai si des lectures `poc_palier` `sûres` identiques (palier, équipe, Total Contribution, Rank Score) viennent de ≥ `images_min`
    images distinctes : inutile (15 à 35 s l'image) de relire les suivantes."""
    groupes = {}
    for l in lectures:
        d = l.get("detail") or {}
        if d.get("v40") and d.get("v40_sur") and l.get("t") is not None:
            groupes.setdefault((d.get("tier"), l.get("team"), d.get("total_contribution"), l["score"]), set()).add(l["t"])
    return any(len(v) >= images_min for v in groupes.values())


def lire_palier(outils, png, config, texte, st, journal=lambda m: None):
    """v40 : valeurs de l'écran de palier du POC refonte (`poc_palier.lire`) ou None (illisible, ou plus de `poc_refonte.zones_max_images` images
    déjà lues pour cette vidéo : les lectures par ancres sont chères). Retourne {"palier": valeurs}."""
    cfg = config.get("poc_refonte") or {}
    if st.get("paliers", 0) >= cfg.get("zones_max_images", 12):
        return None
    st["paliers"] = st.get("paliers", 0) + 1
    try:
        e = poc_palier.lire(outils, png, texte)
    except OcrTropLent:
        st["lentes"] = st.get("lentes", 0) + 1
        return None
    except (RuntimeError, OSError) as ex:
        journal(f"  écran de palier : lecture impossible ({str(ex)[:80]})")
        return None
    e.pop("_candidats", None)
    return {"palier": e} if e else None


def lire_palier_suite(vid, meta, outils, config, chemin, tmp, t0, duree_s, langs, journal, ocr_debug, source, deja=()):
    """v40 (anti-animation, vote ≥ 2 images) : images voisines d'un écran de palier déjà vu à `t0`, à 1 image/s, de `t0 - avant` à
    `t0 + apres` (`poc_refonte.suite_avant_s` = 3, `suite_apres_s` = 8), des plus proches de `t0` aux plus lointaines. S'ARRÊTE dès que
    `poc_refonte.images_min` (2) lectures `sûres` identiques (palier, équipe, Total Contribution, Rank Score) sont réunies, `deja` comprises
    (une lecture par ancres coûte environ 15 s). Retourne (lectures de palier, nombre d'images lues)."""
    cfg, rc = config["pc"]["images"], config.get("poc_refonte") or {}
    debut = max(0, int(t0) - rc.get("suite_avant_s", 3))
    fenetre = int(min(duree_s - debut, int(t0) - debut + rc.get("suite_apres_s", 8)))
    if fenetre <= 0:
        return [], 0
    st, n, lectures = {"candidates": 0, "lentes": 0}, 0, []
    images_min = rc.get("images_min", 2)

    def cle(l):
        d = l.get("detail") or {}
        return (l["video_id"], d.get("tier"), l.get("team"), d.get("total_contribution"), l["score"]) if d.get("v40_sur") else None

    stables = {}
    for l in deja:
        if cle(l):
            stables.setdefault(cle(l), set()).add(l.get("t"))
    # 29/12 (-30o59czVGs) : écran Results affiché moins de 2 s en fin de vidéo, une seule image à 1 image/s : voisines prises toutes les 0,5 s
    images = sorted(outils.images(chemin, [(debut, fenetre, 0.5)], tmp, prefixe=f"p{int(t0)}_"), key=lambda x: (abs(x[0] - t0), x[0]))
    lues, lues_max = 0, rc.get("suite_max_lectures", 4)
    for k, (t, png) in enumerate(images):
        if t == t0 or lues >= lues_max or any(len(v) >= images_min for v in stables.values()):
            Path(png).unlink(missing_ok=True)
            continue
        n += 1
        texte = _ocr_image(outils, png, langs, cfg, st, complet=True)
        if ocr_ecrans.detecter(texte) == "poc_palier":
            _garder(ocr_debug, vid, "palier", t, texte, png)
            lues += 1
            ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, lire_palier(outils, png, config, texte, st, journal))
            lectures += ls
            for l in ls:
                if cle(l):
                    stables.setdefault(cle(l), set()).add(t)
        Path(png).unlink(missing_ok=True)
    return lectures, n


def lire_results_gb(vid, meta, outils, config, chemin, tmp, t0, duree_s, langs, journal, ocr_debug, source, cherche, pas=1, zones_max=None):
    """v11-v12 : lit les images à 1 image/s à partir de `t0`. `cherche` : `t0` est un HUD de fin de run (chrono ≤ 15 s),
    l'écran Results est cherché dans les `gb.recherche_results_s` (30) secondes ; sinon `t0` est une image déjà
    reconnue comme Results. Une fois l'écran trouvé, TOUTES ses images sont lues jusqu'à la fin de la vidéo
    (au plus `gb.results_fin_max_s` = 60 s après) : l'écran s'anime, la plus complète est gardée par
    `ocr_ecrans.fusionner_results`. Retourne (lectures, nombre d'images, première image Results | None, dernier t lu)."""
    cfg, gb_cfg = config["pc"]["images"], config.get("gb", {})
    cherche_s, cap = gb_cfg.get("recherche_results_s", 30), gb_cfg.get("results_fin_max_s", 60)
    fenetre = int(min(duree_s - t0, (cherche_s if cherche else 0) + cap))
    if fenetre <= 0:
        return [], 0, None, int(t0)
    st, n, trouve, dernier, lectures, zones_lues = {"candidates": 0, "lentes": 0}, 0, None if cherche else t0, int(t0), [], 0
    popup, nets = None, []      # dernier t sous « Rage Rewards » ; t des écrans Results sans popup
    for t, png in outils.images(chemin, [(int(t0), fenetre, pas)], tmp, prefixe=f"r{int(t0)}_"):
        if (trouve is None and t > t0 + cherche_s) or (trouve is not None and t > trouve + cap):
            Path(png).unlink(missing_ok=True)
            break
        n, dernier = n + 1, t
        texte = _ocr_image(outils, png, langs, cfg, st, complet=True)
        _garder(ocr_debug, vid, "recherche", t, texte, png)
        type_ecran = ocr_ecrans.detecter(texte)
        if "rage rewards" in (texte or "").lower() and type_ecran in RESULTATS_TYPES:
            popup = t
        elif type_ecran in RESULTATS_TYPES:
            nets.append(t)
        if trouve is None and type_ecran in RESULTATS_TYPES:
            trouve = t
            journal(f"  écran Results trouvé à {t} s")
        zones = None
        if type_ecran in ZONES_TYPES and zones_lues < (zones_max or gb_cfg.get("zones_max_images", 12)):   # les zones sont chères (plusieurs OCR par zone)
            zones = lire_zones_results(outils, png, config, type_ecran, texte, langs)
            zones_lues += 1
        ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, zones)
        _elements_hud(png, config, ls)
        _chasseurs_results(png, texte, config, meta, ls)
        lectures += [l for l in ls
                     if _est_results_gb(l) or (l["mode"] == "gb" and l["score_source"] == "record")      # + Personal Record du salon
                     or (l.get("detail") or {}).get("ecran") == "combat_sans_chrono"]                     # + HUD au chrono illisible (SPEC v19)
        Path(png).unlink(missing_ok=True)
    if popup is not None and not any(x > popup for x in nets):
        # 25/12 (Yuta IxSH6hHvgnM) : la popup est fermée et l'écran quitté en moins de 2 s : à 1 image/s l'écran net n'est jamais vu.
        # On relit les 3 secondes qui suivent à 2 images/s
        faits = set()
        for t_img, png in outils.images(chemin, [(popup + 0.5, 3, 0.5)], tmp, prefixe=f"rn{int(popup)}_"):
            t = int(t_img)                  # `t` reste entier partout ; une seule image nette comptée par seconde
            if t in faits:
                Path(png).unlink(missing_ok=True)
                continue
            n += 1
            texte = _ocr_image(outils, png, langs, cfg, st, complet=True)
            _garder(ocr_debug, vid, "recherche", t, texte, png)
            type_ecran = ocr_ecrans.detecter(texte)
            if type_ecran in RESULTATS_TYPES and "rage rewards" not in texte.lower():
                zones = lire_zones_results(outils, png, config, type_ecran, texte, langs)
                ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, zones)
                _elements_hud(png, config, ls)
                _chasseurs_results(png, texte, config, meta, ls)
                lectures += [l for l in ls if _est_results_gb(l)]
                faits.add(t)
            Path(png).unlink(missing_ok=True)
    if trouve is None:
        journal(f"  écran Results non trouvé entre {int(t0)} et {dernier} s")
    else:
        pleines = [l for l in lectures if l["score"] is not None and l["score_source"] != "record"]
        journal(f"  écran Results lu de {int(t0)} à {dernier} s : {n} image(s), {len(pleines)} lecture(s) avec Rage Count")
    return lectures, n, trouve, dernier


def lire_bot_suite(vid, meta, outils, config, chemin, tmp, t0, duree_s, langs, ocr_debug, source, avant=4, apres=8):
    """21/12 : écran RESULT du BOT vu à `t0` : ses images voisines à 1 image/s, lues par zones. Le tri 4 ne lit qu'une image toutes les 10 s :
    la règle « même temps sur >= 2 images » (v27, inchangée) n'était presque jamais atteignable. Fenêtre large : le tri 4 d'une vidéo de plus
    de 2 min ne décode que les images clés, `t0` y est faux de quelques secondes. S'arrête à 3 lectures contrôlées identiques.
    Retourne (lectures, nombre d'images)."""
    cfg, st, lectures, n, stables = config["pc"]["images"], {"candidates": 0, "lentes": 0}, [], 0, {}
    debut = max(0, int(t0) - avant)
    fenetre = int(min(duree_s - debut, int(t0) - debut + apres + 1))
    if fenetre <= 0:
        return [], 0
    for t, png in outils.images(chemin, [(debut, fenetre, 1)], tmp, prefixe=f"bs{debut}_"):
        if any(v >= 3 for v in stables.values()):
            Path(png).unlink(missing_ok=True)
            continue
        n += 1
        zb = lire_zones_bot(outils, png, config)
        valide = ocr_ecrans.zones_bot_valides(zb)
        texte = _ocr_image(outils, png, langs, cfg, st, complet=True)
        if ocr_ecrans.detecter(texte) == "bot" or valide:
            _garder(ocr_debug, vid, "recherche", t, texte or " ", png, "bot")
            ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t,
                                                  {"armes_sjw_vides": zone_armes_bot(png, config), "bot": zb if valide else None})
            for l in ls:
                if l["mode"] == "bot":
                    lectures.append(l)
                    if (l.get("detail") or {}).get("v27_sur"):
                        stables[l["score"]] = stables.get(l["score"], 0) + 1
        Path(png).unlink(missing_ok=True)
    return lectures, n


FIN_GARDEE_S = 40      # secondes de fin de vidéo gardées par le balayage BOT des vidéos en diagnostic


def balayer_bot(vid, meta, outils, config, chemin, tmp, duree_s, langs, journal, ocr_debug, source, deja=(), fin=None, horloge=time.monotonic):
    """21/12 : aucun chrono BOT `sûr` après le tri 4 : TOUTE la vidéo à 1 image / `bot.balayage_pas_s` (2) s, 720p, au test rapide des gabarits
    (`chrono_gabarits.ressemble`, sans tesseract). Chaque écran RESULT trouvé est lu par `lire_bot_suite`. `deja` : instants déjà lus.
    Retourne (lectures, nombre d'images, instants trouvés). Lecture seule : la règle v27 ne change pas."""
    pas, n, lectures, trouves = (config.get("bot") or {}).get("balayage_pas_s", 2), 0, [], []
    for t, png in outils.images(chemin, [(0, int(duree_s), pas)], tmp, prefixe="bb_", hauteur=config["pc"]["images"].get("tri4_hauteur", 720)):
        depasse = fin is not None and horloge() > fin
        if not depasse and not any(-4 <= t - x <= 10 for x in list(deja) + trouves):
            n += 1
            if vid in GARDER_VIDE and t >= duree_s - FIN_GARDEE_S:      # 23/12 (SJGCu1iH6W8) : écran RESULT non reconnu -> l'image de la fin est
                _garder(ocr_debug, vid, "fin", t, " ", png, "bot")         # gardée quand même (vidéos en diagnostic), sinon rien à corriger
            if chrono_gabarits.ressemble(png, config):
                trouves.append(t)
                ls, n2 = lire_bot_suite(vid, meta, outils, config, chemin, tmp, t, duree_s, langs, ocr_debug, source)
                n += n2
                lectures += ls
        Path(png).unlink(missing_ok=True)
    journal(f"  balayage BOT (1 image / {pas} s) : {n} image(s), écran(s) trouvé(s) : {', '.join(f'{t} s' for t in trouves) or 'aucun'}")
    return lectures, n, trouves


def lire_hud_bot(vid, outils, chemin, tmp, lectures, ocr_debug, avant=30):
    """27/12 (vr_GWhoQ3NU) : le RESULT affiche le record et non la run filmée (temps de jeu > Phase 3) : HUD de fin lu à 1 image/s, 1080p,
    dans les `avant` s qui précèdent chaque écran RESULT (`hud_bot`). Retourne (lectures de la meilleure run prouvée, nombre d'images)."""
    cv2, _ = hud_bot.chiffres_gb._cv()
    n, preuves = 0, []
    for l in [x for x in lectures if x["video_id"] == vid and hud_bot.record_affiche(x) is not None]:
        for t0 in hud_bot.instants(l):
            lus, debut = [], max(0, t0 - avant)
            for t, png in outils.images(chemin, [(debut, t0 - debut, 1)], tmp, prefixe=f"hb{t0}_", hauteur=1080):
                n += 1
                img = cv2.imread(str(png))
                h = hud_bot.lire(img) if img is not None else None
                if h:
                    lus.append((t, h))
                    if h["chronos"] & h["phases"]:
                        _garder(ocr_debug, vid, "hudfin", t, " ", png, "hud_bot")
                Path(png).unlink(missing_ok=True)
            temps, ts = hud_bot.temps_de_la_run(lus, hud_bot.record_affiche(l))
            if temps is not None:
                preuves.append(hud_bot.lecture_de_la_run(l, temps, ts))
    return ([min(preuves, key=lambda x: x["score"])] if preuves else []), n


def balayer_palier(vid, meta, outils, config, chemin, tmp, duree_s, langs, journal, ocr_debug, source, fin=None, horloge=time.monotonic):
    """21/12 : aucun écran de palier du POC lu après le tri 4 (1 image / 10 s, l'écran reste souvent moins longtemps) : toute la vidéo à
    1 image / `poc_refonte.balayage_pas_s` (3) s, OCR rapide ; chaque écran trouvé est lu avec ses images voisines (`lire_palier_suite`).
    Retourne (lectures, nombre d'images, instants trouvés). Lecture seule : contrôles (a)(b)(c) et vote >= 2 images inchangés."""
    cfg, st = config["pc"]["images"], {"candidates": 0, "lentes": 0}
    pas, n, lectures, trouves = (config.get("poc_refonte") or {}).get("balayage_pas_s", 3), 0, [], []
    for t, png in outils.images(chemin, [(0, int(duree_s), pas)], tmp, prefixe="bp_"):
        depasse = fin is not None and horloge() > fin
        if not depasse and not any(0 <= t - x <= 10 for x in trouves):
            n += 1
            texte = _ocr_image(outils, png, langs, cfg, st)
            if ocr_ecrans.detecter(texte) == "poc_palier":
                trouves.append(t)
                _garder(ocr_debug, vid, "balayage", t, texte, png)
                ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, lire_palier(outils, png, config, texte, st, journal))
                suite, n2 = lire_palier_suite(vid, meta, outils, config, chemin, tmp, t, duree_s, langs, journal, ocr_debug, source, deja=ls)
                n += n2
                lectures += ls + suite
        Path(png).unlink(missing_ok=True)
    # 28/12 (-30o59czVGs) : écran Results affiché dans la dernière seconde seulement, passé entre deux images du pas de 3 s : fin relue à 1 image/s
    if not trouves and (fin is None or horloge() <= fin):
        debut = max(0, int(duree_s) - 12)
        for t, png in outils.images(chemin, [(debut, int(duree_s) - debut + 2, 1)], tmp, prefixe="bpf_"):
            if not any(0 <= t - x <= 10 for x in trouves):
                n += 1
                texte = _ocr_image(outils, png, langs, cfg, st)
                if ocr_ecrans.detecter(texte) == "poc_palier":
                    trouves.append(t)
                    _garder(ocr_debug, vid, "balayage", t, texte, png)
                    ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, lire_palier(outils, png, config, texte, st, journal))
                    suite, n2 = lire_palier_suite(vid, meta, outils, config, chemin, tmp, t, duree_s, langs, journal, ocr_debug, source, deja=ls)
                    n += n2
                    lectures += ls + suite
            Path(png).unlink(missing_ok=True)
    journal(f"  balayage POC (1 image / {pas} s) : {n} image(s), écran(s) de palier : {', '.join(f'{t} s' for t in trouves) or 'aucun'}")
    return lectures, n, trouves


def balayer_fenetres(vid, meta, outils, config, chemin, tmp, fenetres, duree_s, langs, journal, ocr_debug, source, pas):
    """24/12 (jPHESmPiuXQ) : balaie les seules `fenetres` [[début, fin], …] et continue APRÈS chaque écran Results trouvé (un 2e combat de
    la vidéo, alors que `balayer_results` s'arrête au 1er écran et ne tourne que sans aucun Results). Retourne (lectures, nombre d'images)."""
    lectures, total = [], 0
    for debut, fin_f in fenetres:
        t0, fin_f = debut, min(fin_f, duree_s)
        while t0 < fin_f:
            trouvees, n, t = balayer_results(vid, meta, outils, config, chemin, tmp, fin_f, langs, journal, ocr_debug, source, pas=pas, debut_s=t0)
            lectures, total = lectures + trouvees, total + n
            if t is None:
                break
            t0 = max([t] + [(l.get("detail") or {}).get("t_fin", l.get("t") or 0) for l in trouvees]) + pas
    return lectures, total


def balayer_results(vid, meta, outils, config, chemin, tmp, duree_s, langs, journal, ocr_debug, source, pas=3, debut_s=0):
    """v56 : balayage de rattrapage de TOUTE la vidéo à 1 image / `pas` s quand aucun écran Results n'a été trouvé (`pc_fin.balayage_requis`).
    Dès qu'une image est reconnue comme Results, `lire_results_gb` lit toutes ses images voisines (1 image/s, comme d'habitude) ; le vote
    et les contrôles sont ceux de la fusion existante. Retourne (lectures, nombre d'images, t de la 1re image Results | None)."""
    cfg, st, n = config["pc"]["images"], {"candidates": 0, "lentes": 0}, 0
    for t, png in outils.images(chemin, [(int(debut_s), int(duree_s), pas)], tmp, prefixe="b_"):
        n += 1
        texte = _ocr_image(outils, png, langs, cfg, st, complet=True)
        _garder(ocr_debug, vid, "balayage", t, texte, png)
        type_ecran = ocr_ecrans.detecter(texte)
        Path(png).unlink(missing_ok=True)
        if type_ecran in RESULTATS_TYPES:
            lectures, n2, _, dernier = lire_results_gb(vid, meta, outils, config, chemin, tmp, max(0, int(t - pas)), duree_s, langs, journal,
                                                      ocr_debug, source, False)
            journal(f"  balayage : écran Results trouvé à {t} s, lu jusqu'à {dernier} s")
            return lectures, n + n2, t
    journal(f"  balayage de toute la vidéo (1 image / {pas} s) : {n} image(s), aucun écran Results")
    return [], n, None


def departs_chapitres(meta, res_t, duree_s, config):
    """06/12 (Alexis) : beaucoup de vidéos ont des chapitres dans leur description (`meta.chapitres`, etape1). L'écran Results d'une
    run est juste avant le chapitre suivant (Willian wJ6zC6RxXow : « 0:12 Dark Run », « 3:57 Dark Set » -> Results vers 3:50). Pour
    chaque changement de chapitre `b` sans Results déjà lu autour, on cherche l'écran à partir de b − `gb.chapitres_avant_s` (30) :
    fenêtre de recherche habituelle (`recherche_results_s`) puis lecture de toutes ses images. Au plus `gb.chapitres_max` (8) départs.
    Ne change aucune règle de fiabilité : les lectures passent par la même fusion et les mêmes contrôles."""
    gb_cfg = config.get("gb") or {}
    if not gb_cfg.get("chapitres_actif", True) or "gb" not in (meta.get("mode_guess") or []):
        return []
    avant, maxi = gb_cfg.get("chapitres_avant_s", 30), gb_cfg.get("chapitres_max", 8)
    sortie = []
    chapitres = meta.get("chapitres") or []
    # 23/12 (vidéo à plusieurs modes) : si des libellés nomment le GB, seules les fins de CES chapitres comptent (`chapitres_max` sinon
    # consommé par le POC ou le BoI, et l'écran Results du GB jamais cherché)
    mot_gb = re.compile(r"(?<![a-z0-9])gb(?![a-z0-9])|guild boss|길드", re.IGNORECASE)
    fins_gb = {suivant for (_, lib), (suivant, _) in zip(chapitres, chapitres[1:]) if mot_gb.search(lib)}
    if fins_gb:     # 24/12 (DgJ9oZz6L_Y : « 16:57 GB Light set », Results à 17:00) : la recherche (30 s) doit DÉPASSER le début du chapitre
        avant = gb_cfg.get("chapitres_avant_gb_s", 20)
    for b, _ in chapitres[1:]:
        if fins_gb and b not in fins_gb:
            continue
        if duree_s and b >= duree_s:
            break
        if b < gb_cfg.get("chapitres_debut_min_s", 60) or any(b - avant - 60 <= r <= b + 15 for r in res_t):      # aucune run finie avant 1 min
            continue
        sortie.append((max(0, int(b - avant)), True))
    return sortie[:maxi]


def departs_guides(lectures, vid, res_t, seuil_fin, config):
    """v54 : départs de recherche de l'écran Results GUIDÉS par le chrono du HUD. Un HUD de combat au chrono `c` (15 s < c <=
    `gb.chrono_guide_max_s`, 190) sans Results lu dans les `c` + 90 s qui suivent : la run finit vers t + c, on cherche l'écran
    à partir de t + c − `gb.guide_marge_s` (3 s). Cas qXP0zbsJjxw : seul HUD à chrono 82 à t = 120, jamais cherché (seuil 15 s).
    Retourne [(t_depart, True)] ; le départ garde la fenêtre `recherche_results_s` et la lecture de toutes les images ensuite."""
    gb_cfg = config.get("gb") or {}
    maxi, marge = gb_cfg.get("chrono_guide_max_s", 190), gb_cfg.get("guide_marge_s", 3)
    sortie = []
    for h in lectures:
        d = h.get("detail") or {}
        c, t = d.get("chrono_hud"), h.get("t")
        if (h.get("video_id") != vid or d.get("ecran") != "combat" or t is None or not isinstance(c, (int, float))
                or not seuil_fin < c <= maxi or any(t <= r <= t + c + 90 for r in res_t)):
            continue
        sortie.append((max(0, int(t + c - marge)), True))
    return sortie
