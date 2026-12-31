"""Tri 1 : score provisoire dans le texte (titre, description, sous-titres).
Référence : docs/SPEC_ETAPE1.md §2. Tout score trouvé ici est provisoire :
exact false, confidence a_verifier ; la vidéo continue aux tris suivants."""
import re
import unicodedata

import boi
import poc_palier
from hotm_ecran import lire_porte
from scores import NON_GERE, degats_gb, extraire
from bot_saison import NOTE_CHALLENGE, lire_saison_semaine, titre_challenge
from semaine import bornes, parse_iso, semaine_de

SOURCES_TEXTE = ("titre", "description", "sous-titres")
SOURCES_AVANT_SOUS_TITRES = ("titre", "description", "miniature")


def lecture_vide(meta, mode):
    """Squelette d'une entrée de data/runs/<semaine>/_lectures.json."""
    return {
        "video_id": meta["video_id"],
        "channel_id": meta["channel_id"],
        "channel_title": meta.get("channel_title", ""),
        "published_at": meta["published_at"],
        "lang": meta.get("lang"),
        "mode": mode,
        "regles": None,         # v8 : version des règles du tri 1 qui a produit la lecture (config.tri1_version)
        "bot_season_week": None,  # v9 : `S20-4` lu dans le titre (BOT), contrôle de semaine au classement
        "player_ingame": None,  # v4 : pseudo en jeu (BOT, bandeau du bas), information seulement
        "damage": None,         # v5 : GB, `Final Score` (arrondi si lu sur le Personal Record)
        "gate": None,
        "hunter_mode": None,
        "t": None,
        "stage": None,
        "team": None,
        "score": None,
        "score_source": None,
        "exact": False,
        "confidence": "a_verifier",
        "detail": {},
        "notes": [],
    }


def _mot_entier(mot, texte):
    if mot.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(mot)}(?![a-z0-9])", texte) is not None
    return mot in texte


def notes_alerte_reset(meta, config):
    """v8 §2.2 : vidéo publiée moins de `config.reset_alerte_heures` (3) après le reset de sa semaine : note
    d'alerte, sans effet sur le statut. Retourne [] ou la note."""
    heures = config.get("reset_alerte_heures")
    if not heures or not meta.get("published_at"):
        return []
    ecart = parse_iso(meta["published_at"]) - bornes(semaine_de(meta["published_at"]))[0]
    return ["publiée juste après le reset : semaine précédente ?"] if ecart.total_seconds() < heures * 3600 else []


_AUTRE_MODE = re.compile(r"(?<![a-z0-9])boi(?![a-z0-9])|battlefield of (?:infinity|chaos)|\d\s?r\s+infinity|무한의\s?전장|無限の戦場", re.IGNORECASE)
_MODE_SUIVI = re.compile(r"(?<![a-z0-9])(?:poc|gb|bot)(?![a-z0-9])|guild boss|power of calamity|battlefield of time|권좌|길드|시간의\s?전장", re.IGNORECASE)
_LIGNE_CHAPITRE = re.compile(r"\s*\d{1,2}(?::\d{2}){1,2}\s")
_RC_DOUBLE = re.compile(r"(?<!\d)(\d{2,3})\(\d\)\s?(?=rc(?![a-z]))", re.IGNORECASE)


def texte_des_modes_suivis(texte):
    """23/12 (Willian DgJ9oZz6L_Y, « PoC 19,20R / BoI Sjw 34R / GB 108T 204(5)RC ») : vidéo à plusieurs modes. Retire ce qui parle
    d'un mode non suivi (segment entre « / » ou « | » espacés, ligne) : « 34R » du BoI n'est pas un palier du POC. Un chapitre sans
    mode suivi qui suit un chapitre non suivi (« 8:16 22R Start ») est retiré aussi. « 204(5)RC » = 204 (le plus prudent)."""
    sortie, hors = [], False
    for ligne in _RC_DOUBLE.sub(r"\1", texte or "").split("\n"):
        if _LIGNE_CHAPITRE.match(ligne):
            if _AUTRE_MODE.search(ligne):
                hors = True
            elif _MODE_SUIVI.search(ligne):
                hors = False
            if hors:
                continue
        else:
            hors = False
        sortie.append(" / ".join(x for x in re.split(r"\s+[/|]\s+", ligne) if not _AUTRE_MODE.search(x)))
    return "\n".join(sortie)


def lectures_texte(meta, textes, config):
    """`textes` : liste de (source, texte) dans l'ordre de priorité.
    Retourne (lectures, modes_non_geres). Une lecture au plus par mode : la première
    source qui donne un score ; les autres valeurs vont dans `notes`."""
    lectures, non_geres = [], []
    if "boi" in meta.get("mode_guess", []):     # 31/12 : BOI lu sur le titre d'origine (le texte des autres modes en est retiré)
        lectures += boi.lectures_titre(meta, lecture_vide)
    textes = [(source, texte_des_modes_suivis(texte)) for source, texte in textes]
    meta = {**meta, "title": texte_des_modes_suivis(meta.get("title"))}
    for mode in meta.get("mode_guess", []):
        if mode == "boi":
            continue
        lec = None
        if mode == "poc" and poc_palier.semaine_refonte(meta, config):      # v40 : POC refonte, règles de texte propres
            lec = poc_palier.lecture_texte(meta, textes, config, lecture_vide, notes_alerte_reset(meta, config))
            if lec:
                lectures.append(lec)
            continue
        for source, texte in textes:
            r = extraire(texte, mode, config, source)
            if r == NON_GERE:
                non_geres.append(mode)
                break
            if not r:
                continue
            if lec is None:
                lec = lecture_vide(meta, mode)
                lec.update(score=r["valeur"], score_source=source, regles=config.get("tri1_version"))
                lec["notes"] += notes_alerte_reset(meta, config)
                if mode == "gb":  # v8 : dégâts lus dans le même texte (arrondis : exact false)
                    lec["damage"] = degats_gb(texte, config)
                    if lec["damage"] is not None:
                        lec["detail"]["damage_exact"] = False
                lec["notes"].append(f"score provisoire ({source}) : {r['brut']}")
                if r["autres"]:
                    lec["notes"].append("autres candidats : " + ", ".join(r["autres"]))
                if r.get("semaine_passee"):
                    lec["notes"].append("semaine précédente ?")
                if mode == "hotm":  # v3 : porte d'après le titre (l'écran prime dès qu'il est lu)
                    porte = lire_porte(meta.get("title") or "")
                    lec["gate"] = porte["number"] if porte else None
                if mode == "bot":  # v9-v10 : semaine S<n>-<w> du titre ; ancien mode challenge
                    lec["bot_season_week"] = lire_saison_semaine(meta.get("title"), config)
                    if titre_challenge(meta.get("title"), config):
                        lec["notes"].append(NOTE_CHALLENGE)
            elif r["valeur"] != lec["score"]:
                lec["notes"].append(f"{source} : {r['brut']}")
        if lec:
            lectures.append(lec)
    return lectures, sorted(set(non_geres))


def rc_candidats_texte(lec, maxi=500):
    """v56 : valeurs de Rage Count d'une lecture de TEXTE GB (titre/description) : le score retenu ET les « autres candidats » notés
    (vidéo de 2 runs : « Dark 99T 206RC + Fire 83.4T 202RC »). Seules les valeurs plausibles (1..`maxi`) sont gardées."""
    valeurs = {lec["score"]} if isinstance(lec.get("score"), int) else set()
    for n in lec.get("notes") or []:
        if n.startswith(("autres candidats : ", "titre : ", "description : ")):
            for brut in n.split(" : ", 1)[1].split(", "):
                m = re.fullmatch(r"\s*(?:rage\s*:?\s*)?(\d{1,3})\s*(?:rc|rage)?\s*", brut, re.I)
                if m and 1 <= int(m.group(1)) <= maxi:
                    valeurs.add(int(m.group(1)))
    return valeurs


def remplacer_lectures(toutes, video_id, nouvelles, sources):
    """Remplace les lectures de `video_id` issues de `sources` (idempotent)."""
    gardees = [l for l in toutes if not (l["video_id"] == video_id and l["score_source"] in sources)]
    return gardees + nouvelles


_HORODATAGE = re.compile(r"\d{1,2}(?::\d{2}){1,2}")


def candidats_en_chapitres(lec):
    """v9 (relecture sans clé) : règle des chapitres (§2.2, ≥ 2 horodatages croissants) appliquée aux
    candidats déjà stockés dans `notes` d'une lecture de description (score + « autres candidats »)."""
    brut = []
    for n in lec.get("notes", []):
        if n.startswith("score provisoire (description) : "):
            brut.append(n.split(" : ", 1)[1])
        elif n.startswith("autres candidats : "):
            brut += n.split(" : ", 1)[1].split(", ")
    secondes = []
    for b in brut:
        if _HORODATAGE.fullmatch(b.strip()):
            t = [int(x) for x in b.strip().split(":")]
            secondes.append(sum(v * 60 ** i for i, v in enumerate(reversed(t))))
    return len(secondes) >= 2 and secondes == sorted(secondes) and len(set(secondes)) == len(secondes)


NOTE_HORS_SUJET = "actualités probables (titre)"
NOTE_ECRAN_SCORE = "écran de score non reconnu : à vérifier"


def _sans_accents_minuscules(texte):
    """Minuscules, sans signes diacritiques (NFD sans les marques, puis NFC : le coréen reste composé)."""
    nfd = unicodedata.normalize("NFD", texte or "")
    return unicodedata.normalize("NFC", "".join(c for c in nfd if unicodedata.category(c) != "Mn")).lower()


def mot_hors_sujet(titre, config):
    """v37 §2.3 : premier mot de `config.hors_sujet_mots.mots` trouvé dans le titre (sans accents ni casse ; mot entier pour les mots
    latins, sous-chaîne pour le coréen, le japonais et le chinois), ou None."""
    t = _sans_accents_minuscules(titre)
    for mot in (config.get("hors_sujet_mots") or {}).get("mots") or []:
        m = _sans_accents_minuscules(mot)
        if m and _mot_entier(m, t):
            return mot
    return None


def score_dans_le_texte(lectures, video_id):
    """Une lecture de la vidéo issue du titre, de la description ou des sous-titres porte un score."""
    return any(l.get("video_id") == video_id and l.get("score") is not None and l.get("score_source") in SOURCES_TEXTE for l in lectures)


def score_avant_sous_titres(lectures, video_id):
    """v38 §6 : une lecture de la vidéo issue du titre, de la description ou de la miniature porte un score (sous-titres inutiles)."""
    return any(l.get("video_id") == video_id and l.get("score") is not None and l.get("score_source") in SOURCES_AVANT_SOUS_TITRES for l in lectures)


def titre_hors_sujet_probable(meta, lectures, config, entree=None):
    """v37 §2.3 : titre avec un mot de `hors_sujet_mots` ET aucun score lu dans le texte. Marquage seulement.
    v38 : une vidéo de `duree_max_s` (61) s ou moins n'est marquée que si son `mode_guess` est VIDE ET son tri 2 (miniature) est fait sans
    aucun score (les runs BOT durent 46 à 50 s : `entree` = entrée de processed.json, absente = tri 2 inconnu = jamais marquée)."""
    vid = meta.get("video_id")
    if score_dans_le_texte(lectures, vid):
        return False
    if mot_hors_sujet(meta.get("title"), config):
        return True
    court = (config.get("hors_sujet_mots") or {}).get("duree_max_s")          # v37.2 : shorts (61 s ou moins) sans score
    sec = _duree_s(meta.get("duration"))
    if not (court and sec is not None and sec <= court):
        return False
    if meta.get("mode_guess") or entree is None or (entree.get("pc") or {}).get("tri2") not in ("fait", "absent"):
        return False
    return not score_avant_sous_titres(lectures, vid)


def _duree_s(iso):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return None if not m else sum(int(x or 0) * f for x, f in zip(m.groups(), (3600, 60, 1)))


def mot_rejet_titre(titre, config):
    """v38 §2.3 : mot de `config.rejet_titre.mots` (« mecharashi », autre jeu) dans le titre ET aucun mot de `config.sla_mots` (Solo Leveling,
    Arise, …) dans le même titre -> ce mot (rejet `hors_sujet_titre`), sinon None. Jamais sur la durée ; les autres mots restent un marquage."""
    t = _sans_accents_minuscules(titre)
    trouve = next((m for m in (config.get("rejet_titre") or {}).get("mots") or [] if _mot_entier(_sans_accents_minuscules(m), t)), None)
    if trouve and any(_mot_entier(_sans_accents_minuscules(m), t) for m in config.get("sla_mots") or [] if m):
        return None
    return trouve


def mot_autre_mode(titre, config):
    """21/12 : mot de `config.rejet_titre.autres_modes` (« clash of memories » : autre mode de SLA, 3nJb48u-fZE classée GB à tort par sa
    description) dans le titre ET aucun mot-clé d'un mode classé dans le même titre -> ce mot, sinon None."""
    from youtube import deviner_modes
    t = _sans_accents_minuscules(titre)
    mots = (config.get("rejet_titre") or {}).get("autres_modes") or []
    trouve = next((m for m in mots if _mot_entier(_sans_accents_minuscules(m), t)), None)
    return None if trouve and deviner_modes(titre, config) else trouve


def marquer_hors_sujet(entree, meta, lectures, config):
    """Pose ou retire `entree["hors_sujet_probable"]` (entrée de processed.json) et sa note. Une vidéo dont le tri 3 a vu un écran de jeu
    (`pc.ecran_jeu`) n'est plus jamais marquée. Retourne True si le marquage a changé."""
    vu = bool((entree.get("pc") or {}).get("ecran_jeu"))
    marque = not vu and entree.get("status") == "en_cours" and titre_hors_sujet_probable(meta, lectures, config, entree)
    avant = bool(entree.get("hors_sujet_probable"))
    notes = [n for n in entree.get("notes", []) if n != NOTE_HORS_SUJET]
    notes = [n for n in notes if n != NOTE_ECRAN_SCORE]
    if marque:
        entree["hors_sujet_probable"] = True
        notes.append(NOTE_HORS_SUJET)
        if (entree.get("pc") or {}).get("ecran_score_non_reconnu"):          # v37.1 : un écran de score sans libellé reconnu a empêché le rejet
            notes.append(NOTE_ECRAN_SCORE)
    else:
        entree.pop("hors_sujet_probable", None)
    if notes:
        entree["notes"] = notes
    else:
        entree.pop("notes", None)
    return marque != avant


def marquer_hors_sujet_semaine(processed, videos, lectures, week, config):
    """Applique `marquer_hors_sujet` à toutes les vidéos de la semaine ; retourne le nombre de marquages changés."""
    return sum(marquer_hors_sujet(p, videos[v], lectures, config) for v, p in processed.items()
               if p.get("week") == week and v in videos)
