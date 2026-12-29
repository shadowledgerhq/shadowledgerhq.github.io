"""Texte OCR d'une image -> écran reconnu -> valeurs lues -> lectures (SPEC_ETAPE1 §3, tris 2 à 4).

L'OCR travaille sur l'image ENTIÈRE : les recadrages par zone sont [EN ATTENTE] des images de référence.
Les libellés reconnus sont ceux de la spec (client anglais : BOT, GB ; coréen : HOTM, POC). Un libellé ou un
nombre non lu vaut None : la lecture reste `a_verifier` (les contrôles arithmétiques de ecrans.py décident).
**Non éprouvé sur de vraies captures** : les tests utilisent des textes OCR synthétiques tirés de la spec.
"""
import re
import unicodedata

import ecrans
import scores
import poc_palier

_ENT = r"(\d{1,3}(?:[,.   ]\d{3})+|\d+)"        # 15 763 121 797 048 | 94,600 | 165
_SEP = r"[^\d\n]{0,8}"                                        # bruit entre le libellé et le nombre
_TEMPS = re.compile(r"(\d{1,2}):(\d{2})\.(\d{3})")


_CONFIG = {}


def _config():
    """Configuration par défaut (libellés GB par langue) quand l'appelant n'en fournit pas."""
    if not _CONFIG:
        from donnees import charger_config
        _CONFIG.update(charger_config())
    return _CONFIG


def sans_accents(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte or "") if unicodedata.category(c) != "Mn")


def _motif(libelle):
    """Libellé -> motif tolérant (sans accents, espaces et retours à la ligne libres, casse indifférente)."""
    mots = sans_accents(libelle).lower().split()
    return r"\s*".join(r"\s*".join(re.escape(c) for c in m) if not m.isascii() else re.escape(m) for m in mots)


def _motif_flou(libelle):
    """Libellé -> motif tolérant aux fautes d'OCR : les mots significatifs (4 lettres ou plus ; tous pour le coréen) sont
    réduits à leur début (6 caractères), sans accents, séparés par n'importe quoi (`Pontuação Final` ~ `Pontuagao Final`).
    Hors alphabet latin (coréen), des espaces sont tolérés entre les caractères (`진행 시간` ~ `진 행 시간`)."""
    mots = sans_accents(libelle).lower().split()
    sig = [m for m in mots if len(m) >= 4 or not m.isascii()] or mots
    # v29 : des mots courts (≤ 3 lettres : `do`, `de`) peuvent s'intercaler (`Rank do Caçador`, `Número de Fúrias`)
    return r"\w*(?:\W+\w{1,3})*\W*".join((r"\s*".join(re.escape(c) for c in m[:6]) if not m.isascii() else re.escape(m[:6])) for m in sig)


def langue_results(texte, config=None):
    """Langue (hors anglais) dont au moins 2 libellés de l'écran Results (`config.gb.libelles.<langue>.results.signaux`)
    figurent dans `texte`, ou None. SPEC v15 : toutes les langues, libellés dans la configuration."""
    bas = sans_accents(texte).lower()
    for langue, lib in (((config or _config()).get("gb") or {}).get("libelles") or {}).items():
        signaux = ((lib.get("results") or {}).get("signaux") or []) if isinstance(lib, dict) else []
        if sum(1 for x in signaux if re.search(_motif_flou(x), bas)) >= 2:
            return langue
    return None


def mise_en_page_results(texte, config=None):
    """`successeur` si l'écran Results porte la ligne « Successor Score » (Hunter Rank décalés vers le bas), sinon `standard`."""
    bas = sans_accents(texte).lower()
    for lib in (((config or _config()).get("gb") or {}).get("libelles") or {}).values():
        for x in ((lib.get("results") or {}).get("successeur") or []) if isinstance(lib, dict) else []:
            if re.search(_motif_flou(x), bas):
                return "successeur"
    return "standard"


def libelles_hud(config=None):
    """[(langue, motif Points, motif compteur de Fúrias/Rage, motif équipe)] d'après `config.gb.libelles` (SPEC §3.1 v15)."""
    sortie = []
    for langue, lib in (((config or _config()).get("gb") or {}).get("libelles") or {}).items():
        hud = lib.get("hud") or {} if isinstance(lib, dict) else {}
        if hud.get("points"):
            compagnons = list(hud.get("rage", [])) + list(hud.get("equipe", [])) + list(hud.get("avertissement", ["WARNING"]))
            sortie.append((langue, "|".join(_motif(x) for x in hud["points"]), "|".join(_motif(x) for x in hud.get("rage", [])) or None,
                           "|".join(_motif(x) for x in compagnons) or None, bool(hud.get("rage_x", True)), bool(hud.get("rage_optionnel", False))))
    return sortie


def langue_hud(texte, config=None):
    """Langue dont les libellés du HUD figurent dans `texte` (Points + compteur de rage ou équipe), ou None."""
    bas = sans_accents(texte).lower()
    for langue, pts, rage, equipe, rage_x, _ in libelles_hud(config):
        if re.search(rf"\b(?:{pts})\b", bas) and ((rage and re.search(rage, bas)) or (equipe and re.search(equipe, bas))
                                                    or re.search(rf"\b(?:{pts})\W{{0,6}}\d+(?:[,.]\d{{3}}){{2,}}", bas)):
            return langue              # libellé des Points + compagnon (rage, équipe, WARNING) ou grand nombre groupé
    return None


_RAGE = re.compile(r"rage\s*[gc]oun?t?\b", re.IGNORECASE)
_GROS_NOMBRES = re.compile(r"\d{4,}(?:[,.]\d{3})*|\d{1,3}(?:[,.]\d{3})+")


def compact(texte):
    """v26 : texte sans accents, en minuscules, sans aucun espace (`Phase 1` = `Phase1`, `進行 時間` = `進行時間`)."""
    return re.sub(r"\s+", "", sans_accents(texte or "").lower())


def libelles_bot(cle, config=None):
    """Libellés BOT (`config.bot.libelles.<langue>.<cle>`) de toutes les langues, sans doublon."""
    res = []
    for lib in (((config or _config()).get("bot") or {}).get("libelles") or {}).values():
        if isinstance(lib, dict):
            res += [x for x in lib.get(cle, []) if x not in res]
    return res


def _rx_libelles(libelles):
    return "|".join(_motif(l) for l in libelles)


def normaliser(texte):
    """v11 : tolère les fautes d'OCR courantes du Rage Count (`Rage Gount`, `RageCount`, `Rage Coun`)."""
    return _RAGE.sub("Rage Count", texte or "")


def _entier(s):
    return int(re.sub(r"[,.   ]", "", s))


def _nombre_apres(libelle, texte, rx=_ENT):
    m = re.search(libelle + _SEP + rx, texte, re.IGNORECASE)
    return _entier(m.group(1)) if m else None


def _ligne_apres(titre, texte):
    m = re.search(titre + r"[^\n]*\n\s*([^\n]+)", texte, re.IGNORECASE)
    return m.group(1).strip() if m else None


def _titre_bot_lu(cp, config=None):
    """v27 : un titre de l'écran RESULT du BOT (`config.bot.libelles.<langue>.titre`, sans accents/casse/espaces) figure dans `cp`
    (texte déjà compacté). `Results` en anglais, `RESULT` / `結果` en japonais."""
    return any(compact(l) in cp for l in (libelles_bot("titre", config) or ["Results"]))


def candidat_bot(texte, config=None):
    """v27 : l'image mérite la lecture par zone du RESULT du BOT : titre lu, ou au moins 2 temps `mm:ss.mmm`, ou le mot « phase »
    (l'OCR de l'image entière lit mal ces écrans japonais : `Phase1` -> « Men 4 »)."""
    if ecran_exclu(texte, config) or manual_sans_titre(texte, config):
        return False
    t = normaliser(texte)
    cp = compact(t)
    return _titre_bot_lu(cp, config) or len(_TEMPS.findall(t)) >= 2 or "phase" in cp


_TEMPS_STRICT = re.compile(r"(?<!\d)\d{1,2}:\d{2}\.\d{3}(?!\d)")
_TEMPS_JEU = re.compile(r"(?<!\d)\d{1,2}:\d{2}(?![\d.])")


def _secondes(m):
    mm, reste = m.split(":")
    return int(mm) * 60 + float(reste)


def vote_zone(textes, motif, accord_min=2):
    """v27 : même zone lue sous plusieurs prétraitements -> la valeur au format `motif` (fullmatch sur un mot du texte) lue à
    l'identique par au moins `accord_min` variantes, à égalité la première ; None sinon (jamais une valeur lue une seule fois)."""
    lus = []
    for t in textes:
        for m in re.findall(motif.pattern, t or ""):
            lus.append(m)
            break
    if not lus:
        return None
    meilleur = max(dict.fromkeys(lus), key=lus.count)
    return meilleur if lus.count(meilleur) >= accord_min else None


def zones_bot_lues(lus_phases, lus_temps_jeu, config=None, lus_bandeau=None):
    """v27 : textes OCR par variante (`lus_phases` = liste par ligne de phase de listes de textes ; `lus_temps_jeu` = liste de
    textes) -> {"phases": [secondes...], "temps_jeu": entier en secondes | None}. Les phases doivent croître ; la 1re ligne
    illisible ou non croissante coupe la liste. Pur : aucun accès fichier (testable sans tesseract).
    21/12 : `lus_bandeau` (chrono du bandeau du bas = dernière phase, SPEC §3.1) : lu et différent de la dernière phase, les deux sont écartés
    (jamais tranché) ; dernière phase illisible : le bandeau la donne ; égal : `bandeau: True`."""
    cfg = ((config or _config()).get("bot") or {}).get("zones_lecture") or {}
    accord = cfg.get("accord_min", 2)
    phases = []
    for textes in lus_phases:
        v = vote_zone(textes, _TEMPS_STRICT, accord)
        if v is None:
            break
        s = _secondes(v)
        if phases and s <= phases[-1]:
            break
        phases.append(round(s, 3))
    tj = vote_zone(lus_temps_jeu, _TEMPS_JEU, accord)
    sortie = {"phases": phases, "temps_jeu": int(_secondes(tj)) if tj else None}
    b = vote_zone(lus_bandeau, _TEMPS_STRICT, accord) if lus_bandeau else None
    if b is not None:
        b, n = round(_secondes(b), 3), len(lus_phases)
        if len(phases) == n and phases[-1] == b:
            sortie["bandeau"] = True
        elif len(phases) == n:
            phases.pop()
        elif len(phases) == n - 1 and n > 1 and b > phases[-1]:
            phases.append(b)
            sortie["bandeau"] = True
    return sortie


def zones_bot_valides(zb):
    """v27 : la lecture par zone suffit à reconnaître un écran RESULT du BOT : au moins 2 phases lues, croissantes."""
    return bool(zb) and len(zb.get("phases") or []) >= 2


def ecran_exclu(texte, config=None):
    """v29 : le texte porte un marqueur de `config.ecrans_exclus.marqueurs` (écran qui n'est jamais un écran de score)."""
    cp = compact(texte)
    return any(compact(m) in cp for m in ((config or _config()).get("ecrans_exclus") or {}).get("marqueurs") or [])


def manual_sans_titre(texte, config=None):
    """v29.1 : HUD de combat du BOT (bouton MANUAL, chrono, « NEW Phase 2 00:21.042 −05.244 ») : le texte contient MANUAL sans titre
    RESULT / 結果. Jamais un écran de score BOT, jamais collecté (le HUD du GB, lui, est reconnu par ses libellés avant)."""
    cp = compact(normaliser(texte))
    return "manual" in cp and not _titre_bot_lu(cp, config)


def page_web(texte, config=None):
    """v37 : le texte porte un marqueur de `config.pages_web.marqueurs` (forum, site officiel filmés dans le navigateur) : jamais un écran de jeu."""
    cp = compact(texte)
    return any(compact(m) in cp for m in ((config or _config()).get("pages_web") or {}).get("marqueurs") or [])


def ecran_de_jeu(texte, config=None):
    """v37 (tri 3, §3) : l'image est-elle un écran de jeu du mode ? Écran RECONNU : `detecter` (Results / RESULT, Personal Record, HUD de combat,
    RESULT BOT par ses temps), HUD du BOT (`MANUAL`), composition ou fiche (`config.ecrans_exclus`). Une page web filmée ne l'est jamais."""
    if not texte or page_web(texte, config):
        return False
    cp = compact(texte)
    if any(compact(m) in cp for m in ((config or _config()).get("ecrans_exclus") or {}).get("non_mode") or []):
        return False          # v37.1 : classement de puissance (pt-BR) : écran du jeu, pas du mode
    return bool(ecran_exclu(texte, config) or manual_sans_titre(texte, config) or detecter(texte, config) is not None)


def _result_bot(cp, config=None):
    """21/12 (WiLHSN13pFk t = 36-37 s, client coréen) : écran RESULT du BOT dont l'OCR a perdu les temps. « 진행 시간 », « 다시하기 », « 나가기 »
    sont aussi sur le Results GB coréen : il était classé `gb_results_partiel` et les zones BOT n'étaient jamais lues. « Phase 1/2/3 »
    n'existe que sur le BOT ; le HUD du BOT (« NEW Phase 2 ») n'a pas le libellé du temps de jeu et porte MANUAL. Temps lus par zones."""
    return (re.search(r"phase[123]", cp) is not None and "manual" not in cp
            and any(compact(l) in cp for l in (libelles_bot("play_time", config) or ["Play Time"])))


def detecter(texte, config=None):
    """Type d'écran d'après ses libellés, ou None. `gb_record` avant `gb_results` ; HOTM avant POC. v29 : écran exclu -> None."""
    if ecran_exclu(texte, config):
        return None
    t = normaliser(texte)
    bas = t.lower()
    if "personal record" in bas and ("total rage count" in bas or "group 1" in bas or "total score" in bas
                                     or "challenge count" in bas or "time left in season" in bas):
        return "gb_record"      # salon Guild Boss ; v14 : tolère un OCR abîmé (« Total Rage Gount », « Group? »)
    cpk = re.sub(r"\s+", "", t)      # sans compact() : sans_accents décompose le hangul
    if "개인기록" in cpk and sum(m in cpk for m in ("총점수", "도전횟수", "총격노횟수", "시즌남은시간")) >= 2:
        # v57 (06/12, WERAD lGiP2VegAQo) : salon Guild Boss en coréen (개인 기록 = Personal Record), mêmes zones que l'anglais ;
        # reconnu AVANT langue_results (« 격노 보상 » le faisait lire comme un Results sans rien trouver)
        return "gb_record"
    if _result_bot(compact(t), config):
        return "bot"            # 21/12 : avant `langue_results`, qui prenait le RESULT BOT coréen pour un Results GB
    if poc_palier.detecter(t):
        return "poc_palier"     # v40 : Results du POC refonte (Tier N Team M), valeurs lues par ancres (`pc.lire_palier`)
    if ("플레이어스코어" in cpk or "계승자스코어" in cpk) and "다시하기" in cpk and "나가기" in cpk and "이번기록" not in cpk:
        # 06/12 (WERAD lGiP2VegAQo t=228) : Results GB coréen dont l'image entière est mal lue (fond chargé) : « 헌터 순위 », « 최종 스코어 »,
        # « 격노 횟수 » perdus, seuls « 플레이어 스코어 » / « 계승자 스코어 » et les boutons « 다시하기 » / « 나가기 » restent. Le POC coréen
        # (« 이번 기록 ») est exclu. Valeurs lues par zones ; dégâts exacts seulement si la somme tombe juste.
        return "gb_results_partiel"
    if "final score" in bas and ("hunter rank" in bas or "your points have been registered" in bas):
        return "gb_results"
    cp0 = compact(t).replace("'", "").replace("’", "").replace("‘", "")      # 09/12 : « Player's Score » avec apostrophe (iveoZnBss6I t=252, Results sans Successor jamais reconnu)
    if "hunterrank" in cp0 and ("playersscore" in cp0 or "successorscore" in cp0):
        # v37.2 : « Final Score » masqué par le bandeau « New Record Achieved! » (CnFBmHEzZww, nouveau boss Dargo, ligne
        # Successor Score) : Results reconnu par ses autres libellés, valeurs lues par zones (jamais `sûr` sans le Final Score).
        return "gb_results_partiel"
    if "rage rewards" in bas and "hunter rank" in bas and ("rage count" in bas or "retry" in bas):
        # 09/12 (LOST AJ ib33fX1kB_Q t=620) : popup « Rage Rewards » posé sur le Results ; « Player's Score », « Final Score » et
        # « Tap the screen to continue » perdus par l'OCR de l'image entière. Même traitement que le Results partiel : valeurs lues
        # par zones, `sûr` seulement si la somme des 8 valeurs tombe juste sur le Final Score.
        return "gb_results_partiel"
    if "your points have been registered" in bas or ("rage rewards" in bas and "tap the screen to continue" in bas):
        return "gb_results_partiel"   # v12 : écran Results en animation ; « Rage Rewards » seul = bouton du salon (v14)
    if langue_hud(t):
        # v11 : HUD pendant la run (jamais un écran de résultat) ; v15 : libellés par langue ; chrono illisible sur l'image
        # entière : HUD « incertain », confirmé par la lecture ciblée du chrono (zones_hud)
        return "gb_combat" if chrono_hud(t) is not None else "gb_combat_incertain"
    cp = compact(t)
    if "phase1" in cp and _TEMPS.search(t) and not manual_sans_titre(texte, config) and any(compact(l) in cp for l in (libelles_bot("play_time", config) or ["Play Time"])):
        return "bot"        # v26 : `Phase1` sans espace accepté partout ; `Play Time` / `進行時間` selon la langue
    if len(_TEMPS.findall(t)) >= 2 and _titre_bot_lu(cp, config):
        return "bot"        # v27 : repli, titre RESULT/結果 + au moins 2 temps `mm:ss.mmm` (Phase1 / temps de jeu mal lus) -> `a_verifier`
    if "합산" in t and ("증명" in t or "클리어" in t):
        return "hotm"
    if "이번" in t and ("플레이어 스코어" in t or "계승자 스코어" in t):
        return "poc"
    if t.count("기여도") >= 2:
        # Results du POC refonte en coréen (« 재앙의 권좌 19단계 2팀 », 플레이어/헌터/총 기여도) : jamais un Results GB, dont les signaux
        # coréens (진행 시간, 신기록 달성, 다시하기) figurent aussi sur cet écran (Pj6QzXQ81jQ, classé GB à tort le 28/11)
        return "poc_palier"
    if langue_results(t):
        return "gb_results_partiel"   # v15 : écran Results portugais, coréen… (libellés en configuration) ; valeurs lues par zones
    return None


def _structure_points(brut):
    """Structure des groupes d'un nombre de Points : (ok, séparateur_perdu). Strict : 1er groupe de 1 à 4 chiffres, tous
    les suivants de 3 chiffres. v21 (SPEC v20) : l'OCR peut perdre UN SEUL séparateur : toléré si le 1er groupe a 1 à 4
    chiffres, si au moins 2 séparateurs sont lus et si tous les groupes suivants ont 3 chiffres sauf un seul de 6."""
    jetons = re.split(r"[,. \u00a0\u202f]", brut.strip())
    if len(jetons) < 2 or not all(j.isdigit() for j in jetons) or not 1 <= len(jetons[0]) <= 4:
        return False, False
    longueurs = [len(j) for j in jetons[1:]]
    if all(n == 3 for n in longueurs):
        return True, False
    if len(jetons) - 1 >= 2 and sorted(longueurs).count(3) == len(longueurs) - 1 and longueurs.count(6) == 1:
        return True, True
    return False, False


def points_plausibles(brut, langue, config=None):
    """v17 : Points du HUD plausibles ? Entier lu `brut` (texte OCR). Rejet si : hors de [`gb.hud_points_min` ;
    `gb.hud_points_max` = 1e15] ; ou groupes de milliers incomplets, dans TOUTES les langues (v18 ; l'OCR a perdu des
    groupes : ex. 10375790058 pour 10 375 790 058 xxx) ; v21 : UN séparateur perdu toléré dans les limites de
    `_structure_points` (`7,905,911007,261`). `gb.hud_points_groupes` peut être une liste de langues pour restreindre
    l'exigence. Retourne (ok, raison)."""
    cfg = (config or {}).get("gb") or {}
    brut = (brut or "").strip()
    if not brut:
        return False, "Points illisibles"
    valeur = _entier(brut)
    if not cfg.get("hud_points_min", 10**9) <= valeur <= cfg.get("hud_points_max", 10**15):
        return False, f"Points hors plage ({valeur})"
    groupes = cfg.get("hud_points_groupes", "toutes")
    if (groupes == "toutes" or langue in groupes) and not _structure_points(brut)[0]:
        return False, f"Points sans groupes de 3 chiffres ({brut})"
    return True, None


def chrono_hud(texte):
    """Chrono du HUD GB en secondes : `mm:ss` (≤ 3 min) ou `ss.cc` (sous 1 min, ex. `10.45`) ; None si illisible.
    Les grands nombres (Points) sont retirés d'abord."""
    t = _GROS_NOMBRES.sub(" ", texte or "")
    for m in re.finditer(r"(?<!\d)(\d{1,2})[:;](\d{2})(?!\d)", t):
        if int(m.group(1)) <= 3 and int(m.group(2)) < 60:
            return int(m.group(1)) * 60 + int(m.group(2))
    for m in re.finditer(r"(?<![\d.,])(\d{1,2})\.(\d{2})(?!\d)", t):
        if int(m.group(1)) < 60:
            return int(m.group(1)) + int(m.group(2)) / 100
    return None


def lire_gb_combat(texte, config=None):
    """v11 : HUD du combat GB. Points (information), compteur de rage `xN` (anglais) ou `N` (portugais), chrono.
    Un élément illisible = None. Libellés par langue : `config.gb.libelles.<langue>.hud` (v15)."""
    t = normaliser(texte)
    langue = langue_hud(t, config) or "en"
    lib = {x[0]: x for x in libelles_hud(config)}.get(langue)
    bas = sans_accents(t)
    pts = re.search(rf"(?:{lib[1]})\W{{0,6}}(\d+(?:[,.]\d+)+|\d+)", bas, re.IGNORECASE) if lib else None
    rc = None
    if lib and lib[2]:
        pre = r"[xX×]\s*" if lib[4] else ""
        rc = re.search(rf"(?:{lib[2]})\W{{0,6}}{pre}(\d{{1,3}})(?!\d)", bas, re.IGNORECASE)
    points, rejet, perdu = (_entier(pts.group(1)) if pts else None), None, False
    if pts:
        ok_p, rejet = points_plausibles(pts.group(1), langue, config)
        if not ok_p:
            points = None
        else:
            perdu = _structure_points(pts.group(1))[1]
    return {"points": points, "points_rejet": rejet, "points_perdu": perdu, "rage_count": int(rc.group(1)) if rc else None,
            "chrono": chrono_hud(t), "stage": None, "langue": langue, "rage_optionnel": bool(lib and lib[5])}


def lire_bot(texte, config=None, zb=None):
    """Écran RESULT du BOT. `zb` (v27) = lecture par zone (`zones_bot_lues`). Chemin v26 (texte entier cohérent : phases, chrono
    du bandeau, temps de jeu) inchangé et seul à pouvoir être `sur` sans répétition ; sinon `via_zones` : phases de la zone (≥ 2) ou
    du texte, temps de jeu du texte ou de la zone, pas de boss (l'OCR du titre est alors trop incertain), `sur` seulement si le
    temps de jeu est lu et cohérent avec la dernière phase ET lu à l'identique sur ≥ 2 images (fusion, `dedoublonner_lectures`)."""
    temps = [int(m) * 60 + int(s) + int(ms) / 1000 for m, s, ms in _TEMPS.findall(texte)]
    phases, chrono = temps, None
    if len(temps) >= 2 and abs(temps[-1] - temps[-2]) < 1e-3:   # le bandeau du bas répète la dernière phase
        phases, chrono = temps[:-1], temps[-1]
    pt_rx = _rx_libelles(libelles_bot("play_time", config) or ["Play Time"])
    pt = re.search(rf"(?:{pt_rx})\D{{0,5}}(\d{{1,2}}):(\d{{2}})", texte, re.IGNORECASE)
    titre = _rx_libelles(libelles_bot("titre", config) or ["Results"])
    boss = _ligne_apres(rf"(?<![A-Za-z])(?:{titre})(?![A-Za-z])", texte)
    play_time = int(pt.group(1)) * 60 + int(pt.group(2)) if pt else None
    res = {"stage": boss, "phases": phases, "chrono": chrono, "play_time": play_time,
           "player_ingame": None, "armes_sjw": None}   # pseudo et armes : [EN ATTENTE] (icônes, recadrage)
    if not (chrono is not None and play_time is not None and phases):      # v27 : texte entier insuffisant
        if zones_bot_valides(zb):                                          # lecture par zone réussie
            res["phases"] = list(zb["phases"])
            if zb.get("temps_jeu") is not None:      # 21/12 : votée sur >= 2 lectures, la zone prime sur le texte entier (lu une seule fois)
                res["play_time"] = zb["temps_jeu"]
            res["chrono"], res["via_zones"], res["stage"] = None, True, None
        elif play_time is None:                                            # repli : titre + ≥ 2 temps, temps de jeu non lu -> a_verifier
            res["chrono"], res["via_zones"], res["stage"] = None, True, None
        # sinon (temps de jeu lu mais bandeau non lu, sans zone) : règle v26 inchangée, `a_verifier` (« écran BOT illisible »)
    return res


def _valeurs_sous_libelles(texte):
    """Mise en page vue le 14/11 (écran Results qui s'affiche) : `Final Score` et `Rage Count` sont deux libellés sur
    une même ligne, leurs valeurs sur la ligne suivante (`1.601.097.999 19`). Retourne (final_score, rage_count)."""
    m = re.search(r"final\s*score[^\n]*rage\s*count[^\n]*\n\s*([^\n]+)", texte, re.IGNORECASE)
    if not m:
        return None, None
    nombres = re.findall(r"\d{1,3}(?:[.,]\d{3})+|\d+", m.group(1))
    if len(nombres) < 2:
        return None, None
    return _entier(nombres[0]), int(nombres[-1]) if re.fullmatch(r"\d{1,3}", nombres[-1]) else None


def _nombre_lignes_suivantes(libelle, texte, lignes=2):
    """Valeur écrite sur l'une des `lignes` lignes qui suivent le libellé (mise en page de l'écran Results en animation)."""
    m = re.search(libelle + r"[^\n]*\n((?:[^\n]*\n?){1,%d})" % lignes, texte, re.IGNORECASE)
    n = re.search(r"\d{1,3}(?:[.,]\d{3})+|\d{4,}", m.group(1)) if m else None
    return _entier(n.group(0)) if n else None


def _rangs(texte):
    """`Hunter Rank k <score>` -> liste de 6 valeurs (None = rang non lu)."""
    rangs = [None] * 6
    for k, v in re.findall(r"hunter\s*rank\s*([1-6])" + _SEP + _ENT, texte, re.IGNORECASE):
        rangs[int(k) - 1] = _entier(v)
    return rangs


def lire_gb_results(texte):
    final_sous, rc_sous = _valeurs_sous_libelles(texte)
    return {"stage": _ligne_apres(r"\bResults\b", texte),
            "player_score": _nombre_apres(r"player'?s\s*score", texte) or _nombre_lignes_suivantes(r"player'?s\s*score", texte),
            "hunter_ranks": _rangs(texte),
            "final_score": _nombre_apres(r"final\s*score", texte) or final_sous,
            "rage_count": _nombre_apres(r"rage\s*count", texte, r"(\d{1,3})(?!\d)") or rc_sous,
            "play_time": (re.search(r"play\s*time\D{0,5}(\d{1,2}:\d{2})", texte, re.IGNORECASE) or [None, None])[1],
            "new_record": "new record" in texte.lower()}


def lire_gb_record(texte):
    groupes = {}
    for g, rc, deg in re.findall(r"group\s*([12])" + _SEP + r"(\d{1,3})(?!\d)[^\d\n]{1,12}(\d+(?:[.,]\d+)?\s*[KMBT])\b", texte, re.IGNORECASE):
        groupes[int(g)] = {"rage_count": int(rc), "damage": deg.replace(" ", "").replace(",", ".")}
    for g in re.findall(r"group\s*([12])\s*no\s*hist", texte, re.IGNORECASE):   # v15/v16 : groupe sans run cette semaine
        groupes.setdefault(int(g), {"no_history": True})
    for g, rc, deg in re.findall(r"그룹\s*([12])" + _SEP + r"(\d{1,3})(?!\d)[^\d\n]{0,12}(\d+(?:[.,]\d+)?\s*[KMBT])\b", texte, re.IGNORECASE):
        groupes.setdefault(int(g), {"rage_count": int(rc), "damage": deg.replace(" ", "").replace(",", ".")})     # v57 : libellés coréens
    tl = re.search(r"time\s*left\s*in\s*season\D{0,6}((?:\d+\s*d)?\s*(?:\d+\s*h)?\s*(?:\d+\s*m)?)", texte, re.IGNORECASE)
    temps = tl.group(1).strip() if tl and tl.group(1).strip() else temps_coreen(texte)
    return {"stage": None, "groups": groupes,
            "total_rage_count": _nombre_apres(r"total\s*rage\s*count", texte, r"(\d{1,4})(?!\d)") or _nombre_apres(r"총\s*격\s*노\s*횟\s*수", texte, r"(\d{1,4})(?!\d)"),
            "total_score": _nombre_apres(r"total\s*score", texte) or _total_coreen(texte),
            "challenge_count": _nombre_apres(r"challenge\s*count", texte, r"(\d+)") or _nombre_apres(r"도\s*전\s*횟\s*수", texte, r"(\d+)"),
            "time_left": temps}


def _total_coreen(texte):
    """24/12 (Eden nP3zgzBMcCE) : `총 점수` partage sa ligne avec `도전 횟수 2` : seul un nombre à séparateurs de milliers (>= 1 000 000),
    peu après le libellé, est le Total Score (jamais le nombre de défis)."""
    m = re.search(r"총\s*점\s*수[\s\S]{0,60}?(?<![\d,.])(\d{1,3}(?:[,.]\d{3}){2,})(?![\d,.]*\d)", texte or "")
    return _entier(m.group(1)) if m else None


def temps_coreen(texte):
    """v57 : `시즌 남은 시간 4일 9시간` -> `4d 9h` (jours 일, heures 시간, minutes 분), ou None."""
    m = re.search(r"남은\s*시간\s*(?:(\d+)\s*일)?\s*(?:(\d+)\s*시간)?\s*(?:(\d+)\s*분)?", texte or "")
    if not m or not any(m.groups()):
        return None
    return " ".join(f"{v}{u}" for v, u in zip(m.groups(), "dhm") if v)


def lire_hotm(texte):
    m = re.search(r"RESULT\s*[—–-]\s*([^\n]+)", texte)
    return {"clear": _nombre_apres(r"클리어", texte), "proof_bonus": _nombre_apres(r"증명\s*보너스", texte),
            "total": _nombre_apres(r"합산\s*결과", texte),
            "record": _nombre_apres(r"이번\s*기록", texte),     # jamais « 기존 기록 »
            "stage": m.group(1).strip() if m else None, "proof_level": None}


def lire_poc(texte):
    return {"record": _nombre_apres(r"이번\s*기록", texte), "sjw": _nombre_apres(r"플레이어\s*스코어", texte),
            "successor": _nombre_apres(r"계승자\s*스코어", texte), "hunters": None, "stage": None}


LECTEURS = {"gb_results_partiel": lire_gb_results, "gb_combat": lire_gb_combat, "bot": lire_bot, "gb_results": lire_gb_results, "gb_record": lire_gb_record, "hotm": lire_hotm, "poc": lire_poc}


def _entier_court(texte, chiffres=3):
    m = re.search(rf"(?<!\d)(\d{{1,{chiffres}}})(?!\d)", texte or "")
    return int(m.group(1)) if m else None


def _temps_zone(texte):
    m = re.search(r"(\d{1,2}):(\d{2})", texte or "")
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else None


def interpreter_zones(zones, config):
    """Textes lus dans les zones ciblées (`config.gb.zones`) -> valeurs (None = illisible)."""
    return {"stage": boss_connu(zones.get("boss"), config), "player_score": _nombre_zone(zones.get("joueur")),
            "hunter_ranks": [_nombre_zone(zones.get(f"rang_{k}")) for k in range(1, 7)],
            "final_score": _nombre_zone(zones.get("final")), "rage_count": _entier_court(zones.get("rage")),
            "play_time": _temps_zone(zones.get("temps"))}


def rc_apres_final(texte):
    """v38 : Final Score (≥ 4 groupes de milliers) suivi d'un entier de 1 à 3 chiffres sur la même ligne (`20,271,045,215,627 177`) -> cet
    entier (Rage Count), sinon None. Sert seulement à recouper une zone dont le « 1 » étroit est perdu ; jamais seul."""
    m = re.search(r"\d{1,3}(?:[.,]\d{3}){3,}\s+(\d{1,3})(?!\d)", texte or "")
    return int(m.group(1)) if m else None


def _appliquer_zones(ecran, zones, config):
    """v13 : la valeur d'une zone ciblée prime sur celle de l'image entière ; si les deux diffèrent, note
    `écart OCR zone/image : <champ>`. Format non 16:9 : zones non appliquées, note `format non standard`."""
    notes = ecran.setdefault("notes_extra", [])
    if zones.get("format_ok") is False:
        notes.append("format non standard")
        return
    z = interpreter_zones(zones, config)
    if zones.get("_gabarits"):                    # 06/12 : candidats des gabarits de chiffres (`chiffres_gb`), départagés par la somme à la fusion
        ecran["gabarits"] = zones["_gabarits"]
    if zones.get("_cadre"):
        notes.append("bandes noires : zones recalées")
    if zones.get("_layout") == "successeur":      # ligne « Successor Score » : valeur lue à part, comptée dans la somme des scores
        ecran["successeur_present"] = True
        ecran["successor_score"] = _nombre_zone(zones.get("successeur")) if _nombre_zone(zones.get("successeur")) is not None \
            else (0 if re.fullmatch(r"\s*0\s*", zones.get("successeur") or "") else None)
    for champ in ("stage", "player_score", "final_score", "rage_count", "play_time"):
        if z[champ] is None:
            continue
        image = ecran.get(champ)
        if champ == "rage_count" and image is None:
            image = ecran.get("rage_count_texte")
        if (champ == "rage_count" and isinstance(image, int) and image > z[champ] and str(image).endswith(str(z[champ]))):
            notes.append("RC de la zone amputé du 1er chiffre : texte entier retenu")      # v38 : « 7 » / « 77 » dans la zone, « 177 » dans le texte
            ecran["rage_count"] = image
            continue
        if image is not None and image != z[champ] and (champ != "stage" or boss_connu(image, config)):
            notes.append(f"écart OCR zone/image : {champ}")
        ecran[champ] = z[champ]
    if ecran.get("rage_count") is None and zones.get("_rage_gabarits") is not None:
        # 09/12 : tesseract ne lit ni la zone ni le texte (LOST AJ ib33fX1kB_Q, INVINCIBLE DRrkqD-fOIw, HS Retro iveoZnBss6I) : le gabarit lit
        # le compteur ; seul, il ne rend jamais la run « sûre » (somme exacte des scores exigée, RC confronté au HUD à la fusion)
        ecran["rage_count"] = zones["_rage_gabarits"]
        notes.append("RC lu par gabarits de chiffres (tesseract vide)")
    # 21/12 : les gabarits de chiffres priment sur tesseract pour les deux grands compteurs. Mesuré sur les 115 images archivées de runs exactes :
    # aucune confusion de chiffre des gabarits (seulement des nombres coupés, donc plus courts), alors que tesseract confond 5/9 et 5/0 de la
    # même façon sur plusieurs images (ZORO ICBktZM68iQ : 107205… x3 au lieu de 107209…). Jamais une valeur plus courte.
    finals = (zones.get("_gabarits") or {}).get("final_score") or []
    if finals and all(str(max(finals)).endswith(str(f)) for f in finals):      # {51011, 45696744851011} : même nombre, coupé
        finals = [max(finals)]
    for champ, g in (("rage_count", zones.get("_rage_gabarits")), ("final_score", finals[0] if len(finals) == 1 else None)):
        lu = ecran.get(champ)
        if g is not None and (lu is None and champ == "final_score" or lu is not None and lu != g and len(str(g)) >= len(str(lu))):
            ecran[champ] = g
            notes.append(f"{champ} relu par gabarits de chiffres")
    rangs = list(ecran.get("hunter_ranks") or [None] * 6)
    for k, v in enumerate(z["hunter_ranks"]):
        if v is None:
            continue
        if rangs[k] is not None and rangs[k] != v:
            notes.append(f"écart OCR zone/image : hunter_rank_{k + 1}")
        rangs[k] = v
    ecran["hunter_ranks"] = rangs


def _appliquer_zones_hud(ecran, zones, config):
    """HUD dont le chrono n'est pas lu sur l'image entière : zones `config.gb.zones_hud` (chrono, Points, compteur de rage)."""
    if zones.get("format_ok") is False:
        return
    ch = chrono_hud(zones.get("hud_chrono"))
    if ch is not None:
        ecran["chrono"] = ch
    m = re.search(r"\d+(?:[,.]\d{3})+|\d+", zones.get("hud_points") or "")
    if m and ecran.get("points") is None:
        ok_p, rejet = points_plausibles(m.group(0), ecran.get("langue"), config)
        if ok_p:
            ecran["points"] = _entier(m.group(0))
            ecran["points_perdu"] = _structure_points(m.group(0))[1]
        else:
            ecran["points_rejet"] = rejet
    rc = _entier_court(zones.get("hud_rage"))
    if rc is not None and ecran.get("rage_count") is None:
        ecran["rage_count"] = rc


def _appliquer_zones_record(ecran, zones, config):
    """Personal Record du salon : lecture ciblée (`config.gb.zones_record`, fractions) de `Total Score`, `Total Rage Count`,
    `Challenge Count`, du RC et des dégâts de chaque groupe, de `No history` et de `Time Left in Season`. La zone prime
    sur l'image entière (note `écart OCR zone/image : <champ>` si elles diffèrent)."""
    notes = ecran.setdefault("notes_extra", [])
    if zones.get("format_ok") is False:
        notes.append("format non standard")
        return
    groupes = {g: dict(v) for g, v in (ecran.get("groups") or {}).items()}
    for g in (1, 2):
        texte_dmg = zones.get(f"g{g}_dmg") or ""
        if re.search(r"no\s*hist", texte_dmg, re.IGNORECASE):
            groupes[g] = {"no_history": True}
            continue
        rc = _entier_court(zones.get(f"g{g}_rc"))
        d = re.search(r"(\d+(?:[.,]\d+)?)\s*([KMBT])", texte_dmg, re.IGNORECASE)
        if rc is not None:
            ancien = (groupes.get(g) or {}).get("rage_count")
            if ancien is not None and ancien != rc:
                notes.append(f"écart OCR zone/image : g{g}_rc")
            groupes[g] = {**(groupes.get(g) or {}), "rage_count": rc}
            if d:
                groupes[g]["damage"] = d.group(1).replace(",", ".") + d.group(2).upper()
    ecran["groups"] = groupes
    for champ, valeur in (("total_rage_count", _entier_court(zones.get("total_rage"), 4)),
                          ("total_score", _nombre_zone(zones.get("total_score"))),
                          ("challenge_count", _entier_court(zones.get("challenge"), 2))):
        if valeur is not None:
            if ecran.get(champ) is not None and ecran[champ] != valeur:
                notes.append(f"écart OCR zone/image : {champ}")
            ecran[champ] = valeur
    tl = re.search(r"(\d+\s*d)?\s*(\d+\s*h)?\s*(\d+\s*m)?", (zones.get("time_left") or "").replace(" ", " "))
    if tl and tl.group(0).strip():
        ecran["time_left"] = " ".join(x.strip() for x in tl.groups() if x)
    elif temps_coreen("남은 시간 " + (zones.get("time_left") or "")):      # v57 : client coréen (`4일 9시간`)
        ecran["time_left"] = temps_coreen("남은 시간 " + (zones.get("time_left") or ""))


def lectures_depuis_texte(texte, meta, config, source, t=None, zones=None):
    """Texte OCR d'une image -> lectures de la vidéo (liste, éventuellement vide). `zones` : textes lus dans les
    zones ciblées de l'écran Results (pc.lire_zones_results)."""
    texte = normaliser(texte)
    type_ecran = detecter(texte, config)
    zb = (zones or {}).get("bot")
    if type_ecran is None and zones_bot_valides(zb):
        type_ecran = "bot"          # v27 : reconnu par la lecture par zone (≥ 2 phases lues dans les zones des temps)
    if type_ecran is None:
        return []
    if type_ecran == "poc_palier":          # v40 : valeurs lues par ancres (`pc.lire_palier`) ; sans elles, rien (écran reconnu mais illisible)
        e = (zones or {}).get("palier")
        lec = ecrans.lecture_poc_palier(meta, {**(e or {}), "t": t}, config, source) if e else None
        if lec:
            lec["regles"] = config.get("tri1_version")
        return [lec] if lec else []
    ecran = {**(lire_gb_combat(texte, config) if type_ecran in ("gb_combat", "gb_combat_incertain") else lire_bot(texte, config, zb) if type_ecran == "bot" else LECTEURS[type_ecran](texte)), "t": t}
    if type_ecran in ("gb_results", "gb_results_partiel"):
        ecran["stage"] = _boss_du_hud(texte, config) or ecran["stage"]     # v12 : nom normalisé si le boss est connu
        if zones is not None:
            if ecran.get("rage_count") is None:      # v38 : libellés illisibles (coréen) : RC = entier juste après le Final Score
                ecran["rage_count_texte"] = rc_apres_final(texte)
            _appliquer_zones(ecran, zones, config)
            if ecran.get("rage_count_texte") is not None and ecran.get("rage_count") is None:
                ecran["rage_count"] = ecran["rage_count_texte"]
            ecran.pop("rage_count_texte", None)
        type_ecran = "gb_results"
    if type_ecran == "gb_combat_incertain":
        if zones is not None:
            _appliquer_zones_hud(ecran, zones, config)
        if ecran.get("chrono") is None:
            # v20 : chrono illisible : lecture « sans chrono » si les Points sont plausibles (rattachée par regrouper_hud)
            ecran["stage"] = _boss_du_hud(texte, config)
            lec = ecrans.lecture_gb_combat_sans_chrono(meta, ecran, config, source)
            if lec:
                lec["regles"] = config.get("tri1_version")
            return [lec] if lec else []
        type_ecran = "gb_combat"
    if type_ecran == "gb_record" and zones is not None:
        _appliquer_zones_record(ecran, zones, config)
    if type_ecran == "gb_combat":
        ecran["stage"] = _boss_du_hud(texte, config)
        lectures = [ecrans.lecture_gb_combat(meta, ecran, config, source)]
    elif type_ecran == "bot":
        ecran["armes_sjw_vides"] = (zones or {}).get("armes_sjw_vides")      # v26 : zone des armes de SJW du bandeau lue vide (pc.zone_armes_bot)
        lectures = [ecrans.lecture_bot(meta, ecran, config, source)]
    elif type_ecran == "gb_results":
        lectures = [ecrans.lecture_gb_results(meta, ecran, config, source)]
    elif type_ecran == "gb_record":
        lectures = ecrans.lectures_gb_record(meta, ecran, config)
    elif type_ecran == "hotm":
        lectures = [ecrans.lecture_hotm(meta, ecran, config, source)]
    else:
        lectures = [ecrans.lecture_poc(meta, ecran, config, source)]
    lectures = [l for l in lectures if l]
    for l in lectures:
        l["regles"] = config.get("tri1_version")      # v13 : version des règles, aussi sur les lectures d'écran
    if type_ecran in ("gb_results", "gb_results_partiel"):
        # 24/12 (Kalem ZgvjmzmerXE) : le RC du titre voyage avec la lecture d'écran : la lecture de texte peut avoir déjà disparu
        ex = scores.extraire((meta or {}).get("title", ""), "gb", config, "titre")
        if isinstance(ex, dict) and isinstance(ex.get("valeur"), int):
            for l in lectures:
                l.setdefault("detail", {})["rc_titre"] = ex["valeur"]
    return lectures


def _nombre_zone(texte):
    """Nombre lu dans une zone ciblée (ex. `313,099,049`). Rejeté si ses groupes de 3 chiffres sont incomplets ou en
    trop (SPEC v15 : `64,299,126,425` pour 64 299 126 429 862 est un défaut de zone, pas une valeur)."""
    m = re.search(r"\d[\d.,]*\d|\d", texte or "")
    return _entier(m.group(0)) if m and re.fullmatch(r"\d{1,3}(?:[.,]\d{3}){2,}", m.group(0)) else None


def zone_valide(nom, texte, config=None):
    """La lecture d'une zone a-t-elle un format plausible ? Sert au vote entre variantes de prétraitement (pc.lire_zones_results)."""
    t = texte or ""
    if nom == "boss":
        return bool(boss_connu(t, config or _config()))
    if nom in ("player_score", "joueur", "final", "total_score") or nom.startswith("rang_"):
        return _nombre_zone(t) is not None
    if nom in ("rage", "g1_rc", "g2_rc", "challenge"):
        return _entier_court(t) is not None
    if nom == "total_rage":
        return _entier_court(t, 4) is not None
    if nom == "temps":
        return _temps_zone(t) is not None
    if nom == "hud_chrono":
        return chrono_hud(t) is not None
    if nom == "hud_points":
        return bool(re.search(r"\d+(?:[,.]\d{3})+", t))
    if nom == "hud_rage":
        return _entier_court(t) is not None
    if nom in ("g1_dmg", "g2_dmg"):
        return bool(re.search(r"\d+(?:[.,]\d+)?\s*[KMBT]\b|no\s*hist", t, re.IGNORECASE))
    if nom == "time_left":
        return bool(re.search(r"\d+\s*(?:[dhm]|일|시간|분)", t, re.IGNORECASE))
    return bool(t.strip())


ZONES_COMPTEURS = ("rage", "g1_rc", "g2_rc", "challenge", "total_rage", "hud_rage")


def reunir_gabarits(lectures):
    """06/12 : {champ: [valeurs]} des gabarits de chiffres (`detail.gabarits`) de toutes les lectures d'une run, réunis."""
    sortie = {}
    for l in lectures:
        for champ, vals in ((l.get("detail") or {}).get("gabarits") or {}).items():
            sortie.setdefault(champ, set()).update(int(v) for v in vals)
    return {k: sorted(v) for k, v in sortie.items()}


def _somme_juste(retenu, final, detail):
    """Somme Player's Score + Successor + 6 Hunter Rank retenus = Final Score (sans rien changer)."""
    vals = [retenu.get(c) for c in ecrans.CHAMPS_SOMME[:7]]
    if None in vals or final is None:
        return False
    if detail.get("successeur_present") and detail.get("successor_score") is None:
        return False
    return sum(vals) + (detail.get("successor_score") or 0) == final


def remettre_en_ordre(rangs, gabarits):
    """29/12 (rKUNMtBr1i0 : rang 4 lu 958… pour 358… à l'écran) : le jeu classe les Hunter Rank par ordre décroissant. Une valeur qui dépasse celle
    du rang lu au-dessus est donc fausse : elle est remplacée par la valeur des gabarits de même longueur si UNE SEULE rétablit l'ordre. Sinon rien
    ne change (le contrôle reste en échec). Retourne (rangs, numéros des rangs relus)."""
    rangs, relus = list(rangs), []
    for k in range(1, len(rangs)):
        haut = next((r for r in reversed(rangs[:k]) if r is not None), None)
        if rangs[k] is None or haut is None or rangs[k] <= haut:
            continue
        bas = next((r for r in rangs[k + 1:] if r is not None), 0)
        bons = {v for v in (gabarits or {}).get(f"hunter_rank_{k + 1}", []) if len(str(v)) == len(str(rangs[k])) and bas <= v <= haut}
        if len(bons) == 1:
            rangs[k] = bons.pop()
            relus.append(k + 1)
    return rangs, relus


def resoudre_par_gabarits(votes, gabarits, detail):
    """06/12 : candidats = valeurs lues par tesseract (`votes`) ET par les gabarits (`gabarits`), Successor compris (ligne vue par la
    mise en page, lue par tesseract ou par les gabarits). Retourne (choix avec `successor_score`, note) si toutes les combinaisons exactes
    donnent le même Final Score (`ecrans.final_par_candidats`), sinon None."""
    cand = {c: sorted(set(votes.get(c, {})) | set(gabarits.get(c, []))) for c in ecrans.CHAMPS_SOMME}
    sucs = set(gabarits.get("successor_score", []))
    if detail.get("successor_score") is not None:
        sucs.add(detail["successor_score"])
    res = ecrans.final_par_candidats(cand, sorted(sucs) if sucs else None)
    if not res:
        return None
    choix, n = res
    if detail.get("successeur_present") and choix.get("successor_score") is None:
        choix["successor_score"] = 0      # 21/12 : ligne Successor affichée, « 0 » isolé illisible : la somme juste sans elle prouve qu'elle vaut 0
    return choix, f"somme exacte par gabarits de chiffres : Final Score {choix['final_score']} ({n} combinaison{'s' if n > 1 else ''} exacte{'s' if n > 1 else ''})"


def consensus_zone(nom, textes, config=None):
    """Lectures d'une même zone sous plusieurs prétraitements -> la plus fréquente parmi les lectures plausibles ; à égalité,
    la première variante ; sans lecture plausible, la première lecture non vide."""
    valides = [t for t in textes if zone_valide(nom, t, config)]
    if nom in ZONES_COMPTEURS and len(valides) > 1:
        # v37 : un compteur dont le 1er chiffre étroit (« 1 ») est perdu donne une lecture plus courte (177 lu 7 à l'échelle 2) :
        # une lecture dont les chiffres sont la FIN d'une autre lecture plus longue est écartée (l'OCR perd des chiffres, il n'en répète pas)
        chiffres = {t: str(_entier_court(t, 4)) for t in valides}
        valides = [t for t in valides if not any(len(c) > len(chiffres[t]) and c.endswith(chiffres[t]) for c in chiffres.values())]
    if valides:
        normalises = [re.sub(r"\s+", " ", t.strip()) for t in valides]
        return max(dict.fromkeys(normalises), key=normalises.count)
    return next((t for t in textes if t.strip()), "")


def boss_connu(texte, config, seuil=0.75):
    """Nom de boss de `config.gb.boss_noms` reconnu dans un court texte (recadrage), avec tolérance aux fautes d'OCR."""
    import difflib
    lignes = [re.sub(r"[^\w ]|\d|_", "", l).strip().lower() for l in (texte or "").splitlines()]
    for nom in (config.get("gb") or {}).get("boss_noms", ["Giant Statue"]):
        if any(l and difflib.SequenceMatcher(None, l, nom.lower()).ratio() >= seuil for l in lignes):
            return nom
    return None


def _boss_du_hud(texte, config):
    """Nom du boss en haut du HUD, seulement s'il figure dans `config.gb.boss_noms` : une cible secondaire
    (`Temple Altar`) n'est jamais prise comme `stage`."""
    for nom in (config.get("gb") or {}).get("boss_noms", ["Giant Statue"]):
        if re.search(re.sub(r"\s+", r"\\s*", re.escape(nom).replace("\\ ", " ")), texte, re.IGNORECASE):
            return nom
    return None


def regrouper_hud(lectures, config=None):
    """v12 : les lectures de combat (`detail.ecran == "combat"`, sans score) d'une vidéo sont regroupées par run (le
    chrono repart à la hausse : > `gb.hud_nouvelle_run_s`, 20 s). Par run, une lecture : chrono le plus bas,
    `hud_rage_count` le plus haut (information), et `damage` = `Points` de la lecture au chrono le plus bas SI ce
    chrono est ≤ `gb.hud_chrono_points_s` (5 s) : dégâts provisoires (`damage_exact: false`, `damage_source: hud`).
    Jamais un RC. Idempotent : les lectures déjà regroupées sont reprises comme lectures brutes."""
    cfg = (config or {}).get("gb") or {}
    seuil, chrono_max = cfg.get("hud_nouvelle_run_s", 20), cfg.get("hud_chrono_points_s", 5)
    est_hud = lambda l: (l.get("detail") or {}).get("ecran") == "combat"
    ecran_de = lambda l: (l.get("detail") or {}).get("ecran")
    hud = [l for l in lectures if est_hud(l)]
    sans_chrono = [l for l in lectures if ecran_de(l) == "combat_sans_chrono" and l.get("t") is not None]
    sortie = [l for l in lectures if not est_hud(l)]
    delai = cfg.get("hud_chrono_deduit_s", 2)
    for vid in sorted({l["video_id"] for l in hud}):
        runs = []
        for l in sorted((x for x in hud if x["video_id"] == vid), key=lambda x: (x["t"] is None, x["t"] or 0)):
            if not runs or l["detail"]["chrono_hud"] > runs[-1][-1]["detail"]["chrono_hud"] + seuil:
                runs.append([])
            runs[-1].append(l)
        for run in runs:
            dernier = min(run, key=lambda x: x["detail"]["chrono_hud"])
            rcs = [x["detail"]["hud_rage_count"] for x in run if x["detail"].get("hud_rage_count") is not None]
            par_t = {}                           # v31 : élément lu sur le losange de chaque portrait, par image (`t`)
            for x in run:
                dx = x["detail"]
                for t_i, els in (dx.get("elements_hud_par_t") or ({str(x["t"]): dx["elements_hud"]} if dx.get("elements_hud") else {})).items():
                    par_t[t_i] = els
            d = {**dernier["detail"], "hud_rage_count": max(rcs) if rcs else None,
                 "t_debut": min(x["detail"].get("t_debut", x["t"]) for x in run), "t_fin": max(x["detail"].get("t_fin", x["t"]) for x in run)}
            # v20 (SPEC v19) : Points d'un HUD sans chrono lisible qui suit de ≤ 2 s un HUD au chrono lu ≤ 5 s, sans autre écran
            # entre eux ; le plus tardif est gardé (`detail.points_deduits`), contrôlé plus tard contre le Final Score
            deduits = [x["detail"]["points_deduits"] for x in run if x["detail"].get("points_deduits")]
            for ref in (x for x in run if x["detail"]["chrono_hud"] <= chrono_max and x["t"] is not None):
                for sc in sans_chrono:
                    if (sc["video_id"] == vid and 0 < sc["t"] - ref["t"] <= delai and not any(
                            o["video_id"] == vid and o["t"] is not None and ref["t"] < o["t"] < sc["t"]
                            for o in lectures if ecran_de(o) not in ("combat", "combat_sans_chrono"))):
                        deduits.append({"t": sc["t"], "points": sc["detail"]["hud_points"],
                                        "separateur_perdu": bool(sc["detail"].get("separateur_perdu"))})
            if par_t:
                d["elements_hud_par_t"] = par_t
            if deduits:
                d["points_deduits"] = max(deduits, key=lambda x: x["t"])
            points = d.get("hud_points") if d["chrono_hud"] <= chrono_max else None
            if points is not None and points < cfg.get("hud_points_min", 10**9):    # les scores GB dépassent 1e9 : en dessous, lecture abîmée
                points = None
            if points is not None:
                d.update(damage_exact=False, damage_source="hud")
            sortie.append({**dernier, "damage": points, "detail": d,
                           "notes": [f"HUD : Boss Rage Count x{d['hud_rage_count']}, chrono {d['chrono_hud']}"]})
    return sortie


CHAMPS_RESULTS = ("stage", "player_score", "successor_score", "final_score", "rage_count", "play_time") + tuple(f"hunter_rank_{k}" for k in range(1, 7))


def _valeurs_results(l):
    d = l.get("detail") or {}
    rangs = list(d.get("hunter_ranks") or [None] * 6)
    v = {"stage": l.get("stage"), "player_score": d.get("player_score"), "successor_score": d.get("successor_score"),
         "final_score": l.get("damage"),
         "rage_count": l.get("score"), "play_time": d.get("play_time")}
    v.update({f"hunter_rank_{k + 1}": rangs[k] for k in range(6)})
    return v


def _votes_results(l):
    """Votes par champ : {champ: [[valeur, nombre d'images], …]}. Une lecture fusionnée garde ses votes (idempotence)."""
    deja = (l.get("detail") or {}).get("votes")
    if deja:
        return deja
    return {c: [[v, 1]] for c, v in _valeurs_results(l).items() if v is not None}


def _sans_doublons_anciens(groupe):
    """Une lecture fusionnée avant v23 (sans `detail.par_t`) est abandonnée si des lectures d'image du même écran sont présentes : la
    vidéo a été relue, ses images sont déjà là (sinon elles seraient comptées deux fois)."""
    anciennes = [l for l in groupe if (l.get("detail") or {}).get("votes") and not (l.get("detail") or {}).get("par_t")]
    if not anciennes or len(anciennes) == len(groupe):
        return groupe
    return [l for l in groupe if l not in anciennes]


def _autre_resultat(courant, b):
    """24/12 (jPHESmPiuXQ) : `b` montre un AUTRE écran Results que les images `courant` (essais montés bout à bout, 2 s d'écart) : Rage
    Count et Final Score (plus de 1 %, pas une troncature) changent ensemble, et soit le Player's Score change aussi, soit les anciennes
    valeurs étaient déjà stables sur >= 3 images (un compteur qui monte ne s'arrête pas 2 s pour repartir)."""
    vb = _valeurs_results(b)
    loin = lambda x, y: abs(x - y) > 0.01 * max(x, y) and not (str(x).endswith(str(y)) or str(y).endswith(str(x)))
    if vb.get("rage_count") is None or vb.get("final_score") is None:
        return False
    paires = [(v.get("rage_count"), v.get("final_score")) for v in map(_valeurs_results, courant)]
    for a, paire in zip(courant, paires):
        va = _valeurs_results(a)
        if None in paire or paire[0] == vb["rage_count"] or not loin(paire[1], vb["final_score"]):
            continue
        joueurs = (va.get("player_score"), vb.get("player_score"))
        if (None not in joueurs and loin(*joueurs)) or paires.count(paire) >= 3:
            return True
    return False


def fusionner_results(lectures, config=None):
    """v13 : lectures de l'écran Results d'une vidéo, fusionnées CHAMP PAR CHAMP sur les images consécutives d'un même
    écran : au plus `gb.fusion_max_s` (15 s) entre la première et la dernière image, sans HUD de combat entre elles.
    Par champ : valeur la plus fréquente ; égalité -> `a_verifier` + note `conflit de lecture : <champ>`. La lecture
    fusionnée porte `lecture fusionnée (n images)`, `t` = première image où le `Rage Count` retenu est lu. Sans
    `Rage Count` lu sur aucune image : l'écran n'est pas classé. Contrôles : somme des 6 `Hunter Rank` si tous lus,
    sinon contrôle sans Hunter Rank (ecrans.controle_results_sans_hunter_rank) avec le HUD qui précède.
    Idempotent (les votes sont conservés dans `detail.votes`)."""
    cfg = (config or {}).get("gb") or {}
    fusion_max, fenetre = cfg.get("fusion_max_s", 15), cfg.get("hud_results_fenetre_s", 60)
    est_res = lambda l: (l["mode"] == "gb" and l["score_source"] in ("debut-fin", "video-complete")
                         and (l.get("detail") or {}).get("ecran") != "combat")
    resultats = sorted((l for l in lectures if est_res(l)), key=lambda l: (l["video_id"], l["t"] or 0))
    autres = [l for l in lectures if not est_res(l)]
    huds = [l for l in autres if (l.get("detail") or {}).get("ecran") == "combat"]
    debut = lambda l: (l.get("detail") or {}).get("t_debut", l["t"] or 0)
    fin = lambda l: (l.get("detail") or {}).get("t_fin", l["t"] or 0)

    def instants(h):
        """21/12 : instants où ce HUD a VRAIMENT été lu. Une lecture de HUD regroupée peut aller de la run 1 à la run 2 (09em9YQ1wzg : 170-520 s) :
        prise comme un intervalle, elle coupait l'écran Results de la run 1 (259, 260, 261 s) en morceaux d'une image, jamais « sûrs »."""
        d_h = h.get("detail") or {}
        return {float(x) for x in (d_h.get("elements_hud_par_t") or {})} | {float(x) for x in (h["t"], debut(h), fin(h))}

    def hud_entre(vid, a, b):
        return any(h["video_id"] == vid and h["t"] is not None and any(a < x < b for x in instants(h)) for h in huds)

    ecrans_res, courant = [], []
    for l in resultats:
        if courant and (l["video_id"] != courant[0]["video_id"] or fin(l) - debut(courant[0]) > fusion_max
                        or hud_entre(l["video_id"], max(fin(x) for x in courant), debut(l))
                        or _autre_resultat(courant, l)):
            ecrans_res.append(courant)
            courant = []
        courant.append(l)
    if courant:
        ecrans_res.append(courant)
    sortie = list(autres)
    fin_precedent = {}                                # v31 : fin du Results précédent de la vidéo (rattachement des HUD à la run)
    for groupe in ecrans_res:
        vid_g, deb_g = groupe[0]["video_id"], min(debut(l) for l in groupe)
        prec_g, fin_precedent[vid_g] = fin_precedent.get(vid_g, -1), max(fin(l) for l in groupe)
        if not any(l.get("score") is not None for l in groupe):
            continue                                  # écran vu sans Rage Count lisible : rien à classer
        # v23 : une image = un `t` distinct. Les votes sont comptés par image (`detail.par_t`), jamais par lecture : une vidéo
        # relue (--refaire) ajoute les mêmes images aux lectures déjà fusionnées sans les compter deux fois (RaidenShadow 14 au lieu de 7).
        groupe = _sans_doublons_anciens(groupe)
        par_t, anciens = {}, []
        for l in groupe:
            pt = (l.get("detail") or {}).get("par_t")
            if pt:
                for t_i, vals in pt:
                    par_t[t_i] = {**par_t.get(t_i, {}), **vals}
            elif (l.get("detail") or {}).get("votes"):
                anciens.append(l)                      # lecture fusionnée avant v23 (sans `par_t`), seule de son écran : votes gardés tels quels
            else:
                par_t[l["t"] or 0] = {c: v for c, v in _valeurs_results(l).items() if v is not None}
        # v38 : un Rage Count lu sur une image est écarté s'il est la FIN d'un RC plus long lu sur une autre image (l'OCR perd le « 1 » étroit, il n'en ajoute pas)
        lus_rc = {v["rage_count"] for v in par_t.values() if v.get("rage_count") is not None}
        lus_rc |= {int(k) for l in anciens for k in ((l.get("detail") or {}).get("rc_t") or {}) if str(k).isdigit()}
        amputes = {v for v in lus_rc if any(w > v and str(w).endswith(str(v)) for w in lus_rc)}
        if amputes:
            par_t = {t_i: {c: x for c, x in vals.items() if not (c == "rage_count" and x in amputes)} for t_i, vals in par_t.items()}
        # 24/12 (Willian DgJ9oZz6L_Y : 204 RC lu avec son Final Score sur 3 images, puis 425 = total des 2 groupes sur l'écran suivant,
        # pris pour la fin d'un compteur animé) : après >= 2 images « RC + Final Score » d'accord, une image qui ne porte QUE un RC plus
        # haut n'est plus l'écran Results (un compteur qui monte garde les autres lignes)
        complets = [(t_i, v["rage_count"]) for t_i, v in par_t.items() if "rage_count" in v and "final_score" in v]
        for val in {v for _, v in complets}:
            ts = [t_i for t_i, v in complets if v == val]
            if len(ts) >= 2:
                par_t = {t_i: {} if t_i > max(ts) and set(x) == {"rage_count"} and x["rage_count"] > val else x
                         for t_i, x in par_t.items()}
        votes = {}
        for vals in par_t.values():
            for champ, v in vals.items():
                votes.setdefault(champ, {})
                votes[champ][v] = votes[champ].get(v, 0) + 1
        for l in anciens:
            for champ, liste in _votes_results(l).items():
                for valeur, n in liste:
                    votes.setdefault(champ, {})
                    votes[champ][valeur] = votes[champ].get(valeur, 0) + n
        # 24/12 (jPHESmPiuXQ) : un combat de Guild Boss dure 3 minutes au plus ; « 13:00 » est l'icône d'horloge lue comme un « 1 » devant
        # « 03:00 » : une durée impossible ne compte pas dans le vote (sinon faux conflit et run jamais « sûre »)
        possibles = {v: n for v, n in votes.get("play_time", {}).items() if str(v) <= "03:00"}
        if possibles:
            votes["play_time"] = possibles
        # v15 : compteurs animés (Rage Count, Final Score) : lectures croissantes dans le temps, dernière valeur lue sur
        # ≥ 2 images à la fin = valeur finale ; les valeurs plus petites sont des étapes de l'animation, pas des discordances
        sequence, animes = {}, []
        for champ in ("rage_count", "final_score"):
            seq = {(t_i, vals[champ]) for t_i, vals in par_t.items() if champ in vals}
            for l in anciens:
                seq |= {tuple(x) for x in ((l.get("detail") or {}).get("sequence") or {}).get(champ, [])}
            seq = sorted(seq)
            sequence[champ] = [list(x) for x in seq]
            if seq:
                vals = [v for _, v in seq]
                if len(vals) >= 2 and vals == sorted(vals) and vals[-1] == vals[-2] and any(v < vals[-1] for v in vals):
                    votes[champ] = {vals[-1]: vals.count(vals[-1])}
                    animes.append(champ)
                else:
                    votes[champ] = {}
                    for v in vals:
                        votes[champ][v] = votes[champ].get(v, 0) + 1
        # 05/12 : un Final Score plus petit que l'une des lignes qu'il additionne (Player's Score, Hunter Rank lus sur ≥ 1 image) est
        # impossible : chiffres perdus (« 6 » pour 37,5 T, « 90 696 962 246 » pour ≈ 45 T). Écarté, jamais retenu ; les dégâts restent inconnus.
        ecartes_final = []
        autres_lignes = [max(votes[c].items(), key=lambda kv: kv[1])[0] for c in ecrans.CHAMPS_SOMME if c != "final_score" and votes.get(c)]
        if votes.get("final_score") and autres_lignes:
            plancher = max(autres_lignes)
            ecartes_final = sorted(v for v in votes["final_score"] if v < plancher)
            for v in ecartes_final:
                del votes["final_score"][v]
            if not votes["final_score"]:
                del votes["final_score"]
        retenu, conflits, egalite_final, departage = {}, [], None, None
        for champ, cumul in votes.items():
            classes = sorted(cumul.items(), key=lambda kv: -kv[1])
            retenu[champ] = classes[0][0]
            if champ == "rage_count":      # v14 : ≥ 2 fois plus d'images que toutes les lectures discordantes réunies
                if len(classes) > 1 and classes[0][1] < 2 * sum(n for _, n in classes[1:]):
                    conflits.append(champ)
            elif len(classes) > 1 and classes[0][1] == classes[1][1]:
                if champ == "final_score":
                    egalite_final = [v for v, n in classes if n == classes[0][1]]    # v23 : départagée par le HUD plus bas
                else:
                    conflits.append(champ)
        rc, final = retenu.get("rage_count"), retenu.get("final_score")
        avec_rc = [l for l in groupe if l.get("score") == rc]
        base = min(avec_rc or groupe, key=lambda l: l["t"] or 0)      # relecture : le RC retenu peut changer
        rc_t = {}                                   # valeur de Rage Count -> première image où elle est lue

        def noter(valeur, t_v):
            if valeur is not None and t_v is not None:
                rc_t[str(valeur)] = min(t_v, rc_t.get(str(valeur), t_v))
        for l in groupe:
            noter(l.get("score"), l["t"])
            for k, t_k in ((l.get("detail") or {}).get("rc_t") or {}).items():
                noter(k, t_k)
        n_images = len(par_t) + sum((l.get("detail") or {}).get("n_images", 1) for l in anciens)
        nombre = lambda champ, valeur: votes.get(champ, {}).get(valeur, 0)
        rangs = [retenu.get(f"hunter_rank_{k}") for k in range(1, 7)]
        hud = max((h for h in huds if h["video_id"] == base["video_id"] and h["t"] is not None and base["t"] is not None
                   and 0 <= base["t"] - h["t"] <= fenetre), key=lambda h: h["t"], default=None)
        if egalite_final:                            # v23 : Final Score à égalité, départagé par le dernier `Points` du HUD (jamais le Rage Count)
            tol_h = cfg.get("hud_tolerance", 0.02)
            ded_h = ((hud or {}).get("detail") or {}).get("points_deduits")
            pts_h = [p_ for p_ in ((hud or {}).get("damage"),
                                   ded_h["points"] if ded_h and ded_h["t"] < min(debut(l) for l in groupe) else None) if p_ is not None]
            dans_h = [v for v in egalite_final if any(p_ <= v <= p_ * (1 + tol_h) for p_ in pts_h)]
            if len(dans_h) == 1:
                final = retenu["final_score"] = dans_h[0]
                departage = [v for v in egalite_final if v != final]
            else:
                conflits.append("final_score")
        note_somme = None                            # v20 : lectures contradictoires ou somme fausse -> résolues par l'arithmétique (ecrans.resoudre_par_somme)
        cs = cfg.get("correction_somme", True)
        if cs:
            suc_s, suc_p = (base.get("detail") or {}).get("successor_score"), bool((base.get("detail") or {}).get("successeur_present"))
            cand = {c: sorted(votes.get(c, {}).items(), key=lambda kv: -kv[1]) for c in ecrans.CHAMPS_SOMME}
            haut = [cand[c][0][0] if cand[c] else None for c in ecrans.CHAMPS_SOMME]
            if None not in haut and not (haut[0] + sum(haut[1:7]) + (suc_s or 0) == haut[7] and not any(c in ecrans.CHAMPS_SOMME for c in conflits)
                                         and not egalite_final):
                res = ecrans.resoudre_par_somme(cand, suc_s, suc_p, confusions=n_images >= 2 and (cs is True or bool((cs or {}).get("confusions", True))))   # une valeur corrigée exige ≥ 2 images
                if res:
                    choix, note_somme = res
                    retenu.update(choix)
                    final = choix["final_score"]
                    rangs = [retenu.get(f"hunter_rank_{k}") for k in range(1, 7)]
                    conflits = [c for c in conflits if c not in ecrans.CHAMPS_SOMME]
                    egalite_final = None
        gabarits = reunir_gabarits(groupe)          # 06/12 : chiffres relus par les gabarits de la police du jeu (toutes les images de la run)
        succ_gab = None
        if gabarits and cs:
            d_g = dict(base.get("detail") or {})      # 21/12 : la ligne Successor peut n'être vue que sur une autre image de la run
            if any((l.get("detail") or {}).get("successeur_present") for l in groupe):
                d_g["successeur_present"] = True
            res_g = resoudre_par_gabarits(votes, gabarits, d_g)
            if res_g and (res_g[0]["final_score"] != final or note_somme or conflits or egalite_final
                          or not _somme_juste(retenu, final, base.get("detail") or {})):
                choix, note_somme = res_g
                succ_gab = choix.pop("successor_score")
                retenu.update(choix)
                final = choix["final_score"]
                rangs = [retenu.get(f"hunter_rank_{k}") for k in range(1, 7)]
                conflits = [c for c in conflits if c not in ecrans.CHAMPS_SOMME
                            and not (c == "successor_score" and succ_gab is not None)]      # 24/12 (Kalem) : prouvé par la somme exacte
                egalite_final = None
        rangs, rang_relu = remettre_en_ordre(rangs, gabarits)
        d = {**base["detail"], "player_score": retenu.get("player_score"), "hunter_ranks": rangs,
             "hunter_ranks_lus": sum(r is not None for r in rangs), "play_time": retenu.get("play_time"),
             "new_record": any((l.get("detail") or {}).get("new_record") for l in groupe),
             "votes": {c: [[v, n] for v, n in cumul.items()] for c, cumul in votes.items()},
             "rc_images": nombre("rage_count", rc), "final_images": nombre("final_score", final), "n_images": n_images,
             "rc_t": rc_t, "sequence": sequence, "par_t": [[t_i, par_t[t_i]] for t_i in sorted(par_t)],
             "t_debut": min(debut(l) for l in groupe), "t_fin": max(fin(l) for l in groupe)}
        if gabarits:
            d["gabarits"] = gabarits
        if succ_gab is not None:
            d["successor_score"], d["successeur_present"] = succ_gab, True
        rc_texte = sorted({v for l in groupe for v in ((l.get("detail") or {}).get("rc_texte") or [])})
        duree_v = max([(l.get("detail") or {}).get("duree_video_s") or 0 for l in groupe] or [0])
        ids_h = sorted({i for l in groupe for i in ((l.get("detail") or {}).get("hunter_ids") or [])})
        if ids_h:                                   # v31 : chasseurs reconnus par les portraits du Results (réunion des images)
            d["hunter_ids"] = ids_h
        if rc_texte:
            d["rc_texte"] = rc_texte
        degats_texte = sorted({v for l in groupe for v in ((l.get("detail") or {}).get("degats_texte") or [])})
        if degats_texte:                            # v56 : dégâts (arrondis) du titre / de la description
            d["degats_texte"] = degats_texte
        if duree_v:
            d["duree_video_s"] = duree_v
        # v29 : exception « RC lu sur une seule image, la dernière de la vidéo » (le titre ou la description donne le même RC)
        derniere_ok = bool(duree_v and d["t_fin"] >= duree_v - 1 and rc in rc_texte)
        images_hud = {}                              # v31 : HUD lus avant ce Results, sans autre Results entre eux
        for h in autres:
            dh = h.get("detail") or {}
            if h["video_id"] != vid_g or dh.get("ecran") not in ("combat", "combat_sans_chrono"):
                continue
            for t_i, els in (dh.get("elements_hud_par_t") or ({str(h["t"]): dh["elements_hud"]} if dh.get("elements_hud") else {})).items():
                if prec_g < int(float(t_i)) < deb_g:
                    images_hud[int(float(t_i))] = els
        if images_hud:
            d["elements_hud_images"] = [images_hud[t_i] for t_i in sorted(images_hud)]
            d["elements_hud"] = [e for t_i in sorted(images_hud) for e in images_hud[t_i] if e]
        else:
            d.pop("elements_hud_images", None)
            d.pop("elements_hud", None)
        d.pop("ecran", None)
        d.pop("completude", None)
        d.pop("lectures_identiques", None)
        if hud:
            d["hud_rage_count"] = hud["detail"]["hud_rage_count"]
        notes = []
        for l in groupe:
            for n in l["notes"]:
                if not n.startswith(("contrôle sans Hunter Rank", "Hunter Rank incohérents", "chrono HUD déduit", "séparateur perdu", "lecture fusionnée", "conflit de lecture", "choisi par la somme", "corrigé par la somme", "somme exacte par gabarits", "somme corrigée :", "boss non contrôlé", "contrôle GB", "RC discordant écarté", "compteur animé")) and n not in notes:
                    notes.append(n)
        if note_somme:
            notes.append(note_somme)
        notes += [f"Hunter Rank {k} relu par gabarits de chiffres (ordre)" for k in rang_relu]
        if n_images >= 2:
            notes.append(f"lecture fusionnée ({n_images} images)")
        if animes:
            notes.append("compteur animé")
        if ecartes_final:
            notes.append("Final Score implausible écarté : " + ", ".join(str(v) for v in ecartes_final))
        if departage:
            notes.append(f"conflit final_score départagé par le HUD ({', '.join(str(v) for v in departage)})")
        notes += [f"conflit de lecture : {c}" for c in conflits]
        if "rage_count" not in conflits:            # v14 : chaque valeur de Rage Count écartée est notée
            notes += [f"RC discordant écarté : {v} (t={rc_t.get(str(v))})" for v in votes.get("rage_count", {}) if v != rc]
        lec = {**base, "stage": retenu.get("stage"), "damage": final, "score": rc, "detail": d, "notes": notes,
               "exact": False, "confidence": "a_verifier"}
        if not conflits:
            ok = False
            if d["hunter_ranks_lus"] == 6 and d["player_score"] is not None:   # somme Player's Score + 6 Hunter Rank = Final Score
                ok, pb = ecrans.controle_gb_results(d["player_score"], rangs, final, d.get("successor_score"),
                                                    d["successeur_present"])
                if ok and note_somme and nombre("rage_count", rc) < 2:        # v47 : une valeur choisie/corrigée par la somme exige un RC stable sur ≥ 2 images
                    ok = False
                    lec["notes"].append("somme corrigée : Rage Count lu sur une seule image")
                elif ok:
                    lec.update(exact=True, confidence="sur")
                    if retenu.get("stage") is None:
                        lec["notes"].append("boss non contrôlé")             # v47 : somme exacte, boss illisible : ne bloque pas
            if not ok:
                # v17 : repli sur le contrôle sans Hunter Rank (somme fausse, Player's Score illisible, < 6 rangs)
                complet = d["hunter_ranks_lus"] == 6
                infos = []
                hud_eff, deduit = hud, None
                ded = ((hud or {}).get("detail") or {}).get("points_deduits")
                tol = cfg.get("hud_tolerance", 0.02)
                dans = lambda pts: pts is not None and final is not None and pts <= final <= pts * (1 + tol)
                if (ded and final is not None and ded["t"] < d["t_debut"] and dans(ded["points"])
                        and not dans((hud or {}).get("damage"))):
                    hud_eff, deduit = {**hud, "damage": ded["points"]}, ded["t"]      # v20 : chrono HUD déduit (SPEC v19)
                perdu = ded.get("separateur_perdu") if deduit is not None else (hud or {}).get("detail", {}).get("separateur_perdu")
                ok2, pb2 = ecrans.controle_results_sans_hunter_rank(lec, hud_eff, config or {}, joueur_optionnel=complet, infos=infos,
                                                                  derniere_image_titre=derniere_ok)
                if ok2:
                    lec.update(exact=True, confidence="sur")
                    lec["notes"].append("contrôle sans Hunter Rank")
                    lec["notes"] += infos
                    if deduit is not None:
                        lec["notes"].append(f"chrono HUD déduit (t={deduit})")
                    if perdu and (deduit is not None or (hud or {}).get("damage") is not None):
                        lec["notes"].append("séparateur perdu (OCR)")
                elif complet and d["player_score"] is not None:
                    lec["notes"] += [f"contrôle GB : {p}" for p in pb]
                    lec["notes"] += [f"contrôle sans Hunter Rank : {p}" for p in pb2]
                else:
                    lec["notes"] += [f"contrôle sans Hunter Rank : {p}" for p in pb2]
        sortie.append(lec)
    return _sans_ecrans_repetes(sortie)


def _sans_ecrans_repetes(lectures):
    """21/12 (DEFQI j88otcDGx0g : Results gardé 50 s à l'écran) : un même Results affiché plus de `gb.fusion_max_s`, ou remontré plus loin, donnait
    plusieurs « runs ». Même vidéo, même Rage Count ET même Final Score à l'unité près = la même run : seule la meilleure lecture est gardée
    (sûre d'abord, puis le plus d'images). Un Final absent ou court (< 10^9) ne prouve rien : rien n'est fusionné."""
    cle = lambda l: (l["video_id"], l["score"], l["damage"]) if (
        l.get("mode") == "gb" and (l.get("detail") or {}).get("ecran") != "combat" and l.get("score") is not None
        and l.get("score_source") in ("debut-fin", "video-complete") and (l.get("damage") or 0) >= 10 ** 9) else None
    rang = lambda l: (l.get("confidence") == "sur", (l.get("detail") or {}).get("n_images") or 1, -(l.get("t") or 0))
    meilleure = {}
    for l in lectures:
        k = cle(l)
        if k and (k not in meilleure or rang(l) > rang(meilleure[k])):
            meilleure[k] = l
    return [l for l in lectures if cle(l) is None or meilleure[cle(l)] is l]


def _repetition_bot_v27(lectures):
    """v27 (anti-animation) : les lectures BOT par zone / repli (`detail.v27`) d'un même temps (vidéo, score) sont comptées par
    image distincte (`detail.par_t`, idempotent : une relecture des mêmes images ne double rien). `sur` seulement si le contrôle
    du temps de jeu est bon (`detail.v27_sur`) ET si le temps est lu sur ≥ `bot.zones_lecture.images_min` images (2) ; sinon
    `a_verifier` + note « temps instable (animation ?) ». Une lecture instable dont la 1re phase est celle d'une lecture stable de
    la même vidéo (même run, animation) est écartée. Retourne la liste complète (autres lectures inchangées)."""
    v27 = [l for l in lectures if l.get("mode") == "bot" and (l.get("detail") or {}).get("v27")]
    if not v27:
        return lectures
    images_min = 2
    groupes = {}
    for l in v27:
        d = l["detail"]
        ts = set(d.get("par_t") or []) | ({l["t"]} if l.get("t") is not None else set())
        g = groupes.setdefault((l["video_id"], l["score"]), set())
        g |= ts
    for l in v27:
        d = l["detail"]
        d["par_t"] = sorted(groupes[(l["video_id"], l["score"])])
        stable = bool(d.get("v27_sur")) and len(d["par_t"]) >= images_min
        l["notes"][:] = [n for n in l["notes"] if n != ecrans.NOTE_BOT_INSTABLE]
        if stable:
            l["confidence"], l["exact"] = "sur", True
        else:
            l["confidence"], l["exact"] = "a_verifier", False
            if d.get("v27_sur"):
                l["notes"].append(ecrans.NOTE_BOT_INSTABLE)
    stables = [l for l in v27 if l["confidence"] == "sur"]
    ecartees = set()
    for l in v27:
        if l["confidence"] == "sur" or not (l["detail"].get("phases") or [None])[0]:
            continue
        for s in stables:
            if s["video_id"] == l["video_id"] and s["score"] != l["score"] and s["detail"]["phases"][0] == l["detail"]["phases"][0]:
                ecartees.add(id(l))
                if "lectures instables du même run écartées" not in " ".join(s["notes"]):
                    s["notes"].append("lectures instables du même run écartées")
                break
    return [l for l in lectures if id(l) not in ecartees]


def _repetition_palier(lectures):
    """v40 (anti-animation) : les lectures `poc_palier` d'un même écran (vidéo, palier, équipe, Total Contribution) sont comptées par image
    distincte (`detail.par_t`, idempotent). Le Rank Score retenu est le plus voté ; `sûr` seulement si ses contrôles passent (`v40_sur`) ET
    s'il est lu à l'identique sur ≥ 2 images (`poc_refonte.images_min`) ; sinon `a_verifier` + note. Les autres lectures du même écran sont
    écartées. Retourne la liste complète."""
    v40 = [l for l in lectures if l.get("mode") == "poc" and (l.get("detail") or {}).get("v40")]
    if not v40:
        return lectures
    groupes = {}
    for l in v40:
        d = l["detail"]
        groupes.setdefault((l["video_id"], d.get("tier"), l.get("team"), d.get("total_contribution")), []).append(l)
    ecartees = set()
    for lecs in groupes.values():
        votes = {}
        for l in lecs:
            votes.setdefault(l["score"], set()).update(set(l["detail"].get("par_t") or []) | ({l["t"]} if l.get("t") is not None else set()))
        gagnant = max(votes, key=lambda sc: (len(votes[sc]), any(x["score"] == sc and x["detail"].get("v40_sur") for x in lecs), sc))
        egalite = sum(1 for sc in votes if len(votes[sc]) == len(votes[gagnant])) > 1
        garde = next((x for x in sorted(lecs, key=lambda x: (x.get("t") is None, x.get("t") or 0)) if x["score"] == gagnant), lecs[0])
        garde["detail"]["par_t"] = sorted(votes[gagnant])
        stable = bool(garde["detail"].get("v40_sur")) and len(votes[gagnant]) >= 2 and not egalite
        garde["notes"][:] = [n for n in garde["notes"] if n != ecrans.NOTE_PALIER_INSTABLE]
        if stable:
            garde["confidence"], garde["exact"] = "sur", True
        else:
            garde["confidence"], garde["exact"] = "a_verifier", False
            if garde["detail"].get("v40_sur"):
                garde["notes"].append(ecrans.NOTE_PALIER_INSTABLE)
        ecartees |= {id(x) for x in lecs if x is not garde}
    return [l for l in lectures if id(l) not in ecartees]


def dedoublonner_lectures(lectures):
    """Une même image d'écran est lue à plusieurs instants (1 image / 2 s) : une seule lecture par
    (vidéo, mode, groupe/équipe, score, dégâts) ; la plus tôt dans la vidéo est gardée."""
    lectures = _repetition_palier(_repetition_bot_v27(lectures))
    vues, sortie, gardees = set(), [], {}
    for l in sorted(lectures, key=lambda l: (l.get("t") is None, l.get("t") or 0)):
        cle = (l["video_id"], l["mode"], l.get("team"), l["score"], l.get("damage"), l["score_source"] == "record",
               l["t"] if (l.get("detail") or {}).get("ecran") == "combat" else None)
        if cle not in vues:
            vues.add(cle)
            sortie.append(l)
            gardees[cle] = l
        elif l["mode"] == "bot" and l["confidence"] == "sur" and gardees[cle]["confidence"] != "sur":
            # 22/12 (XA92VSDkb7w) : même score lu plus tôt sans zone (`a_verifier`) et plus tard par zones, confirmé (`sûr`) : la lecture
            # `sûr` remplace l'autre (elle a passé la barre ; la plus tôt ne doit pas l'écraser). Aucun assouplissement.
            sortie[sortie.index(gardees[cle])] = gardees[cle] = l
        elif l["mode"] == "bot" and (l.get("detail") or {}).get("armes_sjw_vides") is not None:
            g = gardees[cle].setdefault("detail", {})          # v26 : la zone des armes lue sur une image doublon n'est pas perdue
            if g.get("armes_sjw_vides") is None:
                g["armes_sjw_vides"] = l["detail"]["armes_sjw_vides"]
    return sortie
