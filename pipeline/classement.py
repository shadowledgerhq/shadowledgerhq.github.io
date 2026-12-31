"""Calcul des classements de la semaine (docs/SPEC_ETAPE1.md §4-5). Idempotent.

Entrée : data/runs/<semaine>/_lectures.json (une entrée par score lu par les tris).
Sorties : poc.json, bot.json, hotm-gate-<n>.json,
_boss.json ; mises à jour de rejected/<semaine>.json, processed.json, channels.json.

Usage : python3 pipeline/classement.py [AAAA-MM-JJ]   (défaut : semaine en cours)
"""
import difflib
import re
import unicodedata
import sys
from collections import defaultdict
from datetime import timezone
from pathlib import Path

import chaines
import chrono_bot
import coherence_gb
import preuves_gb
import verifications
import elements
import gb
import nb_runs
import regles_deduites
import boi
from bot_saison import controler_semaine_bot
from donnees import Donnees, ajouter_rejet, charger_config, mettre_a_jour_index
from semaine import bornes, id_semaine, iso_paris, maintenant, parse_iso, semaine_precedente

UNITES = {"poc": "damage", "bot": "seconds", "gb": "rage_count", "hotm": "points", "boi": "rounds"}
CLES_DETAIL = {"poc": ("sjw", "successor", "hunters"), "hotm": ("clear", "proof_bonus", "proof_level"),
               "gb": ("total_score", "total_rage_count", "challenge_count", "time_left", "hud_rage_count", "damage_source")}


def cle_classement(lec, config):
    mode = lec["mode"]
    if mode == "boi":
        return boi.cle(lec)     # 31/12 : un classement Sung Jinwoo, un classement Hunter
    if mode == "bot":
        return "bot"  # v10 : un seul classement BOT
    if mode == "hotm":
        g = lec.get("gate")
        return f"hotm-gate-{g}" if isinstance(g, int) else config["fichier_hotm_porte_inconnue"]
    return mode


def _inconnue(cle, config):
    return cle == config["fichier_hotm_porte_inconnue"]


def _pub(r):
    return parse_iso(r["published_at"])


def _cle_score(r, mode):
    """Clé de comparaison d'une run : score ; au GB (v5) RC puis dégâts ; au BOT (v34) borne haute d'un chrono incomplet (`_tri`)."""
    if mode == "boi":
        return (r["score"], boi.points(r))
    return gb.cle_run(r) if mode == "gb" else r.get("_tri", r["score"])


def _meilleur(runs, mode):
    return (min if mode == "bot" else max)(runs, key=lambda r: _cle_score(r, mode))


def _tri_score(runs, mode):
    return sorted(runs, key=lambda r: _cle_score(r, mode), reverse=(mode != "bot"))


# --- §4.4 doublons -------------------------------------------------------------

def dedoublonner(runs, config):
    """Retourne (runs gardées, doublons [(run, video_id d'origine)])."""
    modes = config.get("doublon_modes", ["poc"])
    groupes = defaultdict(list)
    for r in runs:
        if r["exact"] and r["mode"] in modes:
            # POC refonte : un boss vaincu donne le même total à chaque palier, deux équipes (1 et 2 lues à l'écran) peuvent donc
            # égaler leur score : l'équipe entre dans la clé (le doublon reste la même run, même équipe, publiée deux fois)
            equipe = r["team"] if r["mode"] == "poc" and r.get("_refonte") and r["team"] in (1, 2) else None
            groupes[(r["_cle"], r["score"], equipe)].append(r)
    retires, doublons = set(), []
    # v3 : hors `doublon_modes` (BOT, HOTM), rien n'est retiré : simple note « doublon possible »
    possibles = defaultdict(list)
    for r in runs:
        if r["exact"] and r["mode"] in ("bot", "hotm") and r["mode"] not in modes:
            possibles[(r["_cle"], r["score"])].append(r)
    for groupe in possibles.values():
        if len({r["channel_id"] for r in groupe}) >= 2:
            groupe.sort(key=lambda r: (_pub(r), r["video_id"]))
            for r in groupe:  # § 4.4 : note `doublon possible : <video_id>` (la plus ancienne des autres vidéos)
                autre = next(x for x in groupe if x["video_id"] != r["video_id"] and x["channel_id"] != r["channel_id"])
                note = f"doublon possible : {autre['video_id']}"
                if note not in r["notes"]:
                    r["notes"].append(note)
    for groupe in groupes.values():
        if len(groupe) < 2:
            continue
        groupe.sort(key=lambda r: (_pub(r), r["video_id"], r["t"] or 0))
        origine = groupe[0]
        for r in groupe[1:]:
            retires.add(id(r))
            if r["channel_id"] != origine["channel_id"]:
                doublons.append((r, origine["video_id"]))
    return [r for r in runs if id(r) not in retires], doublons


# --- §4.5 boss -----------------------------------------------------------------

def _norm_nom(t):
    return re.sub(r"\s+", "", "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn")).lower()


def boss_id(stage, config):
    """v18 : identifiant commun d'un nom de boss (`config.gb.boss_alias`, comparaison sans accents, casse ni espaces) ;
    nom inconnu : le nom lui-même. `stage` garde le texte lu."""
    alias = {_norm_nom(n): i for n, i in {**((config.get("gb") or {}).get("boss_alias") or {}),
                                           **((config.get("bot") or {}).get("boss_alias") or {})}.items() if not n.startswith("_")}
    nom = _norm_nom(stage)
    if nom in alias:
        return alias[nom]
    return _boss_approchant(nom, alias) or stage


def _boss_approchant(nom, alias, part=0.6, bloc_min=9):
    """v56 : nom de boss lu par OCR avec du bruit (« Dargo, the Horn of the Azure Sea 7 a: », « C he Horn of the Azure Sea , Fi ») -> identifiant
    de l'alias dont il partage le plus long bloc commun (>= `part` du nom de l'alias ET >= `bloc_min` caractères), ou, pour un nom court
    (« Dargo »), le nom contenu tel quel dans un alias. Un seul identifiant possible, sinon None : jamais deviné entre deux boss.
    Sans cela, 3 vidéos `sûres` aux lectures différentes d'un même boss rendaient « boss différent » les bonnes runs."""
    if len(nom) < 5:
        return None
    ids = set()
    for cle, i in alias.items():
        if nom in cle and len(nom) >= 5:
            ids.add(i)
            continue
        bloc = difflib.SequenceMatcher(None, nom, cle, autojunk=False).find_longest_match(0, len(nom), 0, len(cle)).size
        if bloc >= bloc_min and bloc >= part * len(cle):
            ids.add(i)
    return ids.pop() if len(ids) == 1 else None


NOTE_RESET = "publiée juste après le reset"


def _juste_apres_reset(r, heures):
    """Vidéo publiée moins de `heures` h après le reset de sa semaine (v34 : boss BOT, `config.bot.reset_boss_heures`)."""
    if not r.get("published_at"):
        return False
    pub = _pub(r)
    return 0 <= (pub - bornes(id_semaine(pub))[0]).total_seconds() < heures * 3600


def controler_boss(runs, cles, config, boss_prec):
    """Modifie les runs (a_verifier + note). Retourne (boss_semaine, cles_non_controlees,
    runs_semaine_precedente)."""
    ref_prec = {b["classement"]: boss_id(b["stage"], config) for b in boss_prec}
    boss, non_controle, precedentes = [], set(), []
    for cle in cles:
        sures = [r for r in runs if r["_cle"] == cle and r["confidence"] == "sur" and r["stage"]]
        videos_par_stage, texte_stage = defaultdict(set), {}
        for r in sures:
            videos_par_stage[boss_id(r["stage"], config)].add(r["video_id"])
            texte_stage.setdefault(boss_id(r["stage"], config), r["stage"])
        nb_videos = len({r["video_id"] for r in sures})
        if nb_videos < config.get("boss_min_videos", 3):
            non_controle.add(cle)
            continue
        ref = sorted(videos_par_stage.items(), key=lambda kv: (-len(kv[1]), kv[0]))[0][0]
        exemple = sures[0]
        boss.append({"classement": cle, "mode": exemple["mode"], "gate": exemple.get("gate"),
                     "stage": texte_stage[ref],
                     "videos": len(videos_par_stage[ref])})
        heures_boss = (config.get("bot") or {}).get("reset_boss_heures") if cle == "bot" else None
        for r in runs:
            if r["_cle"] != cle or not r["stage"]:
                continue
            proche = bool(heures_boss) and _juste_apres_reset(r, heures_boss)
            if boss_id(r["stage"], config) == ref:
                if proche:      # v34 : boss de la semaine confirmé : l'alerte « semaine précédente ? » tombe
                    r["notes"][:] = [n for n in r["notes"] if not n.startswith(NOTE_RESET)]
                continue
            if proche or boss_id(r["stage"], config) == ref_prec.get(cle):          # v34 : < 6 h après le reset, autre boss = semaine précédente
                precedentes.append(r)
            else:
                r["confidence"] = "a_verifier"
                r["notes"].append(f"boss différent : {r['stage']}")
    ids_prec = {id(r) for r in precedentes}
    return boss, non_controle, precedentes, [r for r in runs if id(r) not in ids_prec]


# --- §4.1 sélection des runs d'un joueur ---------------------------------------

def _somme_cle(a, b, mode):
    ka, kb = _cle_score(a, mode), _cle_score(b, mode)
    return tuple(x + y for x, y in zip(ka, kb)) if mode == "gb" else ka + kb


def _choisir_poc(runs, mode="poc"):
    """(runs choisies, ok). v30 : la meilleure PAIRE de runs de groupes / équipes distincts (équipe lue, sinon élément ; un chasseur commun
    vu à l'écran = même groupe). ok = paire distinguée sûrement. Paire « peut » (une équipe connue, l'autre non) : ok faux, ligne
    `a_verifier`. Aucune paire : la meilleure run seule (règle v17)."""
    for niveau, ok in (("oui", True), ("peut", False)):
        paires = [(a, b) for i, a in enumerate(runs) for b in runs[i + 1:] if elements.distinctes(a, b) == niveau]
        if paires:
            a, b = max(paires, key=lambda p: _somme_cle(p[0], p[1], mode))
            return sorted([a, b], key=lambda r: (r["team"] if r["team"] in (1, 2) else 9, tuple(-x if isinstance(x, (int, float)) else x for x in (_cle_score(r, mode) if mode == "gb" else (r["score"],))))), ok
    return ([_meilleur(runs, mode)] if runs else []), False


def choisir_runs(runs, mode):
    if mode in ("bot", "hotm", "boi"):      # une seule performance par joueur : la meilleure de la semaine
        return [_meilleur(runs, mode)], True
    return _choisir_poc(runs, mode)  # POC : une run par équipe ; GB (v5) : une run par groupe


def _dominee(r, choix):
    """v56 : run GB provisoire du MÊME groupe (même élément connu) qu'une run `sûre` retenue, avec un RC inférieur ou égal : doublon / Short
    re-publié ou run plus faible. Elle ne peut ni s'additionner (même groupe) ni remplacer la sûre (RC <=) : elle n'invalide plus la ligne.
    Élément inconnu : jamais écartée."""
    return (r.get("mode") == "gb" and bool(r.get("element")) and isinstance(r.get("score"), (int, float))
            and any(c.get("element") == r["element"] and c["score"] >= r["score"] for c in choix))


def ligne_validee(choix):
    """Ligne dont chaque run a été validée entière par Alexis (`ligne_validee` dans `data/verifications_alexis.json`)."""
    return bool(choix) and all((r.get("detail") or {}).get("ligne_validee") for r in choix)


def degats_exacts_gb(r):
    """06/12 (Alexis, SNG) : dégâts EXACTS d'une run GB = Final Score de l'écran Results contrôlé par l'arithmétique (somme Player's Score
    + 6 Hunter Rank (+ Successor) = Final Score : lecture `exact`), relevé à la main par Alexis (`data/verifications_alexis.json`), ou
    (choix d'Alexis du 06/12) Final Score de l'écran Results identique sur >= 2 images sans autre valeur lue et sans somme fausse.
    Règle des >= 2 images : choix d'Alexis du 06/12/2026 (carte de décision), reconfirmé « Garder la règle » le 16/12/2026 (carte).
    Lu sur une seule image, déduit du HUD, du titre ou du Personal Record : PAS exact. Retourne (bool, raison si faux)."""
    dd = r.get("detail") or {}
    if r.get("damage") is None:
        return False, "dégâts non lus"
    if dd.get("verifie_alexis") and dd.get("damage_exact"):
        return True, None
    if r.get("score_source") == "record":
        return False, "dégâts arrondis du Personal Record"
    if dd.get("damage_source") == "hud":
        return False, "dégâts du HUD (borne basse)"
    if r.get("exact") and dd.get("damage_exact", True):
        return True, None
    if any(str(n).startswith("contrôle GB : somme") for n in r.get("notes") or []):
        return False, "somme Player's Score + Hunter Rank ≠ Final Score"
    n = dd.get("final_images") or 0
    finals = {v for v, _ in (dd.get("votes") or {}).get("final_score") or []}
    if n >= 2 and finals <= {r["damage"]} and r.get("score_source") in ("video-complete", "debut-fin"):
        return True, f"exact : Final Score lu sur {n} images"            # 06/12 (choix d'Alexis) : Final Score identique sur >= 2 images, aucune autre valeur lue, sans somme fausse
    conflits = [str(x)[len("conflit de lecture : "):] for x in r.get("notes") or [] if str(x).startswith("conflit de lecture : ")]
    if conflits:
        pourquoi = "conflit de lecture : " + ", ".join(conflits)
    elif dd.get("player_score") is None:
        pourquoi = "Player's Score illisible"
    elif (dd.get("hunter_ranks_lus") or 0) < 6:
        pourquoi = f"{dd.get('hunter_ranks_lus') or 0}/6 Hunter Rank lus"
    else:
        pourquoi = "somme non vérifiée"
    return False, f"Final Score lu ({n} image{'s' if n > 1 else ''}) sans somme de contrôle ({pourquoi})"


def bot_meilleur_non_confirme(run, lectures):
    """22/12 (rBjpPz-vxUs) : une vidéo montre 18.952 (sûr) PUIS 12.980 (lu, pas encore confirmé) ; la ligne ne peut pas être « sûre » sur le
    moins bon temps. Meilleure lecture d'ÉCRAN non sûre du même joueur : 3 phases croissantes, temps de jeu = dernière phase tronquée (ou
    arrondie). Une valeur mal lue (17.909 pour un temps de jeu de 20) ne bloque rien."""
    def plausible(l):
        d = l.get("detail") or {}
        ph, pt = d.get("phases") or [], d.get("play_time")
        return (l.get("mode") == "bot" and l.get("channel_id") == run["channel_id"] and l.get("confidence") != "sur" and l.get("score")
                and l["score"] < run["score"] and len(ph) == 3 and all(b > a for a, b in zip(ph, ph[1:])) and ph[-1] == l["score"]
                and isinstance(pt, (int, float)) and 0 <= pt - int(ph[-1]) <= 1)
    return min((l for l in lectures if plausible(l)), key=lambda l: l["score"], default=None)


NOTE_ANNONCE = "meilleure performance annoncée par une autre vidéo pas encore lue : "


def meilleur_annonce_non_lu(runs_j, choix):
    """31/12 (Alexis, LIT / Ahmad) : un joueur republie dans la semaine pour améliorer son score. Meilleure performance annoncée (titre,
    description, miniature) par une AUTRE vidéo pas encore lue à l'écran (aucune run exacte) : la ligne ne peut pas être « sûre » sur
    l'ancien score. Une vidéo déjà lue n'est pas concernée (l'écran prime sur le titre). GB : même élément que la run retenue (sinon la
    meilleure), et moins de 1,5 fois son RC (au-delà : total de 2 runs). BOT : au moins 1 s de mieux (titres arrondis)."""
    mode = choix[0]["mode"]
    if mode not in ("gb", "bot"):
        return None
    lues = {r["video_id"] for r in runs_j if r["exact"]} | {r["video_id"] for r in choix}

    def mieux(r):
        if r["video_id"] in lues or r["exact"] or not isinstance(r.get("score"), (int, float)) or not r["score"]:
            return False
        if mode == "bot":
            return r["score"] <= _meilleur(choix, mode)["score"] - 1
        memes = [c for c in choix if r.get("element") and c.get("element") == r["element"]]
        ref = max(c["score"] for c in (memes or choix))
        return ref < r["score"] < 1.5 * ref

    cand = [r for r in runs_j if mieux(r)]
    return _meilleur(cand, mode) if cand else None


def _autre_results(r, exactes):
    """GB : `r` est lue sur un écran Results (dégâts présents) d'une vidéo qui a déjà une run exacte, à plus de 60 s de celle-ci."""
    memes = [e for e in exactes if e["video_id"] == r["video_id"]]
    return (r.get("score_source") in ("debut-fin", "video-complete") and r.get("damage") is not None
            and isinstance(r.get("t"), (int, float)) and bool(memes)
            and all(isinstance(e.get("t"), (int, float)) and abs(r["t"] - e["t"]) > 60 and r.get("score") != e.get("score") for e in memes))


def ligne_joueur(runs_j, cle, config):
    mode = runs_j[0]["mode"]
    exactes = [r for r in runs_j if r["exact"]]
    utiles = exactes or runs_j  # §4.3 : provisoire remplacé par toute run exacte
    if mode == "gb" and exactes:     # 06/12 : une run GB `sûre` (RC confirmé) sans dégâts exacts n'est plus masquée par une run exacte
        utiles = [r for r in runs_j if r["exact"] or r["confidence"] == "sur"]     # d'un autre groupe : elle compte, et la ligne passe « à vérifier »
    if mode == "gb" and exactes:     # v57 : la run « RC du titre » d'une AUTRE vidéo du même joueur reste une 2e run à vérifier (jamais perdue)
        vids = {r["video_id"] for r in utiles}
        utiles = utiles + [r for r in runs_j if (r.get("detail") or {}).get("fallback_titre") and r["video_id"] not in vids and r not in utiles]
        # 23/12 (3KMIQhfvYmg « RC: 405 » = 196 sûr + 209 non exact) : un autre écran Results de la MÊME vidéo (> 60 s d'écart) est une 2e run,
        utiles = utiles + [r for r in runs_j if r not in utiles and _autre_results(r, exactes)]     # même non exacte : jamais masquée
        # 24/12 (Kalem ZgvjmzmerXE) : 2e run d'une AUTRE vidéo, AUTRE élément, dégâts exacts lus au Results mais non `sûre` : jamais masquée
        utiles = utiles + [r for r in runs_j if r not in utiles and (r.get("detail") or {}).get("damage_exact")
                           and all(r["video_id"] != e["video_id"] and elements.distinctes(r, e) == "oui" for e in exactes)]
    sures = [r for r in utiles if r["confidence"] == "sur"]
    choix, ok = choisir_runs(sures, mode) if sures else ([], False)
    nb_requis = 2 if mode in ("poc", "gb") else 1
    une_seule = False
    if mode in ("poc", "gb") and len(choix) == 1:
        # v16 (décision d'Alexis du 14/11) : une seule run `sur` est classée, total = cette run ; une 2e run (autre équipe /
        # autre groupe) trouvée plus tard s'y ajoutera. Si une run provisoire d'une autre équipe existe déjà, le total est
        # incertain : ligne `a_verifier` comme avant.
        concurrentes = [r for r in utiles if r not in sures and (r["team"] is None or r["team"] != choix[0]["team"])
                        and not _dominee(r, choix)]
        une_seule = not concurrentes
        ok = une_seule
    if not (ok and (len(choix) == nb_requis or une_seule)):
        choix, _ = choisir_runs(utiles, mode)
        ok = False
    notes = []
    if mode in ("poc", "gb") and choix and any(r["team"] not in (1, 2) for r in choix):   # v18 : runs de groupe inconnu laissées de côté
        notes += [f"groupes inconnus : 2e run non additionnée ({r['score']}, {r['video_id']})"
                  for r in _tri_score(sures, mode) if r not in choix and r["team"] not in (1, 2)]
    if une_seule:
        notes.append("une seule run")
    elif mode in ("poc", "gb") and len(choix) < 2:
        notes.append("une seule run trouvée")
    if (mode in ("poc", "gb") and len(choix) == 2 and not ok and any(r["team"] is None for r in choix)
            and elements.distinctes(*choix) != "oui"):
        notes.append("équipe illisible" if mode == "poc" else "groupe illisible")
    if mode in ("poc", "gb") and len(choix) == 2 and elements.distinctes(*choix) == "oui":
        n = elements.note_distinction(*choix)         # v30 : groupes distingués par l'élément (chasseurs et / ou titre)
        if n:
            notes.append(n)
    if _inconnue(cle, config):
        notes.append("porte HOTM illisible")
        ok = False
    if mode == "gb" and ok and not ligne_validee(choix) and any(not r.get("element") or r.get("element_source") == "chapitre" for r in choix):      # v56 : pas d'élément lu = jamais « sûr » (GB)
        notes.append("à vérifier : élément de la run non identifié")
        ok = False
    if mode == "gb" and ok:          # 06/12 (Alexis) : « sûr » exige les dégâts EXACTS de CHAQUE run comptée
        manque = [(i, r, degats_exacts_gb(r)[1]) for i, r in enumerate(choix, 1) if not degats_exacts_gb(r)[0]]
        for i, r, raison in manque:
            notes.append(f"à vérifier : dégâts exacts manquants run {i}/{len(choix)} (RC {r['score']}) : {raison}")
        ok = ok and not manque
        for i, r in enumerate(choix, 1):
            ex, motif = degats_exacts_gb(r)
            if ex and motif:
                notes.append(f"run {i}/{len(choix)} (RC {r['score']}) : {motif}")
    sur = ok and all(r["confidence"] == "sur" for r in choix) and not any(r.get("_contradiction") for r in choix)
    return choix, sur, notes


# --- lignes JSON ---------------------------------------------------------------

def _total(choix, mode):
    if mode in ("bot", "hotm", "boi"):
        return choix[0]["score"]
    t = sum(r["score"] for r in choix)
    return round(t, 3) if isinstance(t, float) else t


def construire_ligne(choix, sur, notes_ligne, cle, week):
    mode = choix[0]["mode"]
    principale = _meilleur(choix, mode)
    notes = []
    for i, r in enumerate(choix, 1):
        for n in r["notes"]:
            if len(choix) > 1 and str(n).startswith("promu sûr"):
                # 05/12 : la promotion concerne UNE run ; sans cette étiquette, la note sur une ligne `a_verifier` se lit comme contradictoire
                n = f"run {i}/{len(choix)} (RC {r['score']}) : {n}" + ("" if sur else " ; ligne à vérifier car l'autre run n'est pas confirmée")
            if n not in notes:
                notes.append(n)
    notes += [n for n in notes_ligne if n not in notes]
    ligne = {
        "run_id": f"{cle}-{week}-{principale['video_id']}",
        "week": week,
        "mode": mode,
        "channel_id": principale["channel_id"],
        "player": principale["channel_title"],
        "channel": principale["channel_title"],
        "video_id": principale["video_id"],
        "video_ids": sorted({r["video_id"] for r in choix}, key=lambda v: v != principale["video_id"]),
        "published_at": iso_paris(principale["published_at"]),
        "lang": principale.get("lang"),
        "score": {"total": _total(choix, mode), "runs": [r["score"] for r in choix],
                  "unit": UNITES[mode]},
        "score_source": principale["score_source"],
        "exact": all(r["exact"] for r in choix),
        "confidence": "sur" if sur else "a_verifier",
        "rank": None,
        "notes": "; ".join(notes),
    }
    if mode == "bot" and principale.get("_tri") is not None:
        ligne["_tri"] = principale["_tri"]         # v34 : chrono incomplet trié à sa borne haute (retiré avant l'écriture)
    if mode == "hotm":
        ligne["gate"] = principale.get("gate")
        ligne["hunter_mode"] = principale.get("hunter_mode")
    if mode == "bot":
        ligne["bot_season_week"] = principale.get("bot_season_week")  # v9
        ligne["player_ingame"] = principale.get("player_ingame")  # v4 : information seulement
    if mode == "boi":
        ligne["score"]["points"] = principale["detail"].get("points")
        if not principale["score"]:          # round non écrit dans le titre : jamais « round 0 »
            ligne["score"].update(total=None, runs=[])
    if mode == "gb":
        ligne["_degats"] = gb.somme_degats(choix)  # départage (retiré avant l'écriture)
        ligne["_degats_exacts"] = all(degats_exacts_gb(r)[0] for r in choix)        # v33 / 06/12 : dégâts contrôlés (somme ou relevé d'Alexis) ?
    detail = []
    for r in choix:
        d = {"video_id": r["video_id"], "published_at": iso_paris(r["published_at"]), "t": r["t"],
             "stage": r["stage"], "team": r["team"], "score_source": r["score_source"],
             "exact": r["exact"]}
        if mode == "gb":  # v5 : dégâts de la run (arrondis si lus sur le Personal Record)
            d["damage"] = r.get("damage")
            d["damage_exact"] = None if r.get("damage") is None else degats_exacts_gb(r)[0]   # v7 ; 06/12 : exact = somme contrôlée ou relevé d'Alexis
            dd = r.get("detail") or {}
            # 05/12 : Final Score LU en entier sur l'écran Results (pas le titre, pas le HUD) mais non recoupé par la somme : `damage_lu`
            d["damage_lu"] = bool(r.get("damage") is not None and r.get("score_source") in ("video-complete", "debut-fin")
                                  and dd.get("damage_source") != "hud" and (dd.get("final_images") or 0) >= 1)
            if d["damage_lu"]:
                d["damage_images"] = dd.get("final_images")
        if mode in ("poc", "gb"):        # v30 : élément de la run (`light|fire|water|wind|dark` | null) et sa source
            d["element"], d["element_source"] = r.get("element"), r.get("element_source")
        for k in CLES_DETAIL.get(mode, ()):
            if k in r.get("detail", {}):
                d[k] = r["detail"][k]
        detail.append(d)
    ligne["runs_detail"] = detail
    ligne["_fin"] = max(_pub(r) for r in choix)  # §4.2 : score complet le plus tôt
    return ligne


NOTE_POC_REFONTE = "POC refonte 19/11 : paliers, barème et total des 2 équipes non publiés : à vérifier"
NOTE_EGALITE_DEGAT = "égalité départagée par un dégât non contrôlé"


NOTE_RANG_PLUS_HAUT = "score plus haut non confirmé : "


def ligne_poc_refonte(runs_j, config, week):
    """SPEC v40 §2 : ligne d'un joueur au POC refonte = SON MEILLEUR Rank Score de la semaine (`score.unit: rank_score`). Meilleur Rank Score
    `sûr` s'il existe (un score plus haut non confirmé est signalé en note), sinon le meilleur écran `a_verifier`, sinon le plancher du texte.
    `runs_detail` = les Results du palier de ce Rank Score (Team 1 et Team 2) ; `score.runs` = Total Contribution par équipe (information,
    jamais additionnée en score). `sûr` seulement si `poc_refonte.classement_sur` est vrai ET que les contrôles (a)(b)(c) + 2 images sont passés."""
    ecrans_ = [r for r in runs_j if (r.get("detail") or {}).get("v40")]
    textes = [r for r in runs_j if (r.get("detail") or {}).get("poc_texte")]
    sures = [r for r in ecrans_ if r["confidence"] == "sur"]
    par_score = lambda r: (r["score"], -(_pub(r).timestamp() if hasattr(_pub(r), "timestamp") else 0))
    base = max(sures, key=par_score) if sures else (max(ecrans_, key=par_score) if ecrans_ else max(textes, key=par_score))
    plus_hauts = [r for r in ecrans_ + [t for t in textes if t["detail"].get("poc_texte") == "rank_score"] if r["score"] > base["score"]]
    notes = []
    for r in [base]:
        notes += [n for n in r["notes"] if n not in notes]
    if plus_hauts:
        h = max(plus_hauts, key=lambda r: r["score"])
        notes.append(f"{NOTE_RANG_PLUS_HAUT}{h['score']} ({h['video_id']})")
    if not (config.get("poc_refonte") or {}).get("classement_sur"):
        notes.append(NOTE_POC_REFONTE)
    detail = []
    if base in ecrans_:
        palier = base["detail"].get("tier")
        pool = [r for r in ecrans_ if r["detail"].get("tier") == palier and r.get("team") in (1, 2)] or [base]
        for equipe in (1, 2):
            c = [r for r in pool if r.get("team") == equipe]
            if c:
                detail.append(max(c, key=lambda r: (r["confidence"] == "sur", r["score"])))
        detail = detail or [base]
    else:
        detail = [base]
    runs_detail = []
    for r in detail:
        d = r.get("detail") or {}
        item = {"video_id": r["video_id"], "published_at": iso_paris(r["published_at"]), "t": r["t"], "stage": None, "team": r["team"],
                "score_source": r["score_source"], "exact": r["exact"], "tier": d.get("tier", d.get("palier")),
                "total_contribution": d.get("total_contribution"), "goal_progress": d.get("goal_progress"),
                "team_pct": d.get("team_pct"), "play_time": d.get("play_time"),
                "element": r.get("element"), "element_source": r.get("element_source")}
        runs_detail.append(item)
    sur = bool(base in ecrans_ and base["confidence"] == "sur" and (config.get("poc_refonte") or {}).get("classement_sur"))
    ligne = {
        "run_id": f"poc-{week}-{base['video_id']}", "week": week, "mode": "poc", "channel_id": base["channel_id"],
        "player": base["channel_title"], "channel": base["channel_title"], "video_id": base["video_id"],
        "video_ids": sorted({r["video_id"] for r in detail}, key=lambda v: v != base["video_id"]),
        "published_at": iso_paris(base["published_at"]), "lang": base.get("lang"),
        "score": {"total": base["score"], "runs": [x["total_contribution"] for x in runs_detail if x["total_contribution"] is not None],
                  "unit": "rank_score"},
        "score_source": base["score_source"], "exact": bool(base["exact"]), "confidence": "sur" if sur else "a_verifier",
        "rank": None, "notes": "; ".join(notes), "runs_detail": runs_detail,
    }
    ligne["_fin"] = _pub(base)
    return ligne


def cle_poc_v45(l):
    """SPEC v45 §9 point 2 : (palier, Goal Progress, Rank Score), tous décroissants. Texte sans % : Goal Progress déduit du Rank Score
    (palier du titre → 0 %, « Tier N clear » → 100 %) ; palier absent : déduit du Rank Score (1e6 × (palier − 1 + Goal %/100))."""
    total = l["score"]["total"] or 0
    rd = (l.get("runs_detail") or [{}])[0]
    palier = rd.get("tier")
    if not isinstance(palier, (int, float)) or palier < 1:
        palier = int(total // 1_000_000) + 1
    buts = [r.get("goal_progress") for r in (l.get("runs_detail") or []) if r.get("tier") == palier and isinstance(r.get("goal_progress"), (int, float))]
    if buts:
        but = max(buts)
    else:
        but = max(0.0, min(100.0, (total / 1_000_000 - (palier - 1)) * 100))
    return (palier, but, total)


def _ordonner_poc_refonte(lignes):
    """v45 : tri décroissant (palier, Goal Progress, Rank Score) ; égalité sur les trois = ex aequo (même rang, 1-1-3), aucun 4e critère
    (l'ordre du fichier entre ex aequo suit la date de publication, sans effet sur le rang). `sûr` devant `a_verifier`."""
    cle = lambda l: tuple(-x for x in cle_poc_v45(l)) + (l["_fin"], l["channel_id"])
    classees = sorted((l for l in lignes if l["confidence"] == "sur"), key=cle)
    autres = sorted((l for l in lignes if l["confidence"] != "sur"), key=cle)
    prec = None
    for i, l in enumerate(classees, 1):
        if prec is not None and cle_poc_v45(l) == cle_poc_v45(prec):
            l["rank"] = prec["rank"]
        else:
            l["rank"] = i
        prec = l
    for l in classees + autres:
        del l["_fin"]
    return classees + autres


def ordonner(lignes, mode):
    """Runs classées par rang, puis runs rank null (§4.2, §5.1). GB : à RC égal, somme des dégâts (§4.1)."""
    if mode == "poc" and lignes and all(l["score"].get("unit") == "rank_score" for l in lignes):
        return _ordonner_poc_refonte(lignes)      # v40
    signe = 1 if mode == "bot" else -1

    def cle(l):
        degats = -l.get("_degats", 0) if mode == "gb" else -(l["score"].get("points") or 0) if mode == "boi" else 0
        return (signe * (l.get("_tri", l["score"]["total"]) or 0), degats, l["_fin"], l["channel_id"])

    if mode == "gb":        # v33 : un dégât non contrôlé ne départage jamais une égalité de RC (vote 5/3 du 17/11)
        egaux = {}
        for l in lignes:
            if l["confidence"] == "sur":
                egaux.setdefault(l["score"]["total"], []).append(l)
        for groupe in egaux.values():
            if len(groupe) > 1:
                for l in groupe:
                    if not l.get("_degats_exacts"):
                        l["confidence"] = "a_verifier"
                        l["notes"] = "; ".join(n for n in (l["notes"], NOTE_EGALITE_DEGAT) if n)
    if mode in ("bot", "gb"):   # v35 : écart improbable (< 70 % de la médiane des scores provisoires, ≥ 5 lignes) : hors du top 10 provisoire ; v39 : GB aussi (RC)
        prov = [l for l in lignes if l["confidence"] != "sur"]
        limite = chrono_bot.ecart_improbable([l["score"]["total"] for l in prov])
        for l in prov:
            if limite is not None and (l["score_source"] in chrono_bot.SOURCES_TEXTE or mode == "gb") and l["score"]["total"] < limite:
                if chrono_bot.NOTE_ECART_IMPROBABLE not in l["notes"]:
                    l["notes"] = "; ".join(n for n in (l["notes"], chrono_bot.NOTE_ECART_IMPROBABLE) if n)
    classees = sorted((l for l in lignes if l["confidence"] == "sur"), key=cle)
    autres = sorted((l for l in lignes if l["confidence"] != "sur"),
                    key=lambda l: (chrono_bot.NOTE_ECART_IMPROBABLE in l["notes"],) + cle(l))
    for i, l in enumerate(classees, 1):
        l["rank"] = i
    for l in classees + autres:
        del l["_fin"]
        l.pop("_tri", None)
        l.pop("_degats", None)
        l.pop("_degats_exacts", None)
    return classees + autres


# --- §4.7 saison du Personal Record -------------------------------------------

def controler_saison_record(runs, week, config):
    """Time Left in Season : capture = prochain reset − temps restant. Après `published_at` -> record
    de la saison précédente (rejeté, `semaine_precedente`). Illisible -> a_verifier."""
    _, fin = bornes(week)
    marges = gb.tolerances(config.get("gb"))
    gardees, precedentes, levees = [], [], set()
    for r in runs:
        if r.get("score_source") == "record":
            verdict = gb.saison_precedente((r.get("detail") or {}).get("time_left"), r["published_at"], fin, marges)
            if verdict:
                precedentes.append(r)
                continue
            if verdict is None:
                r["confidence"] = "a_verifier"
                r["notes"].append("saison illisible (Time Left in Season)")
            else:       # v15 : capture de la bonne semaine confirmée par `Time Left in Season` : l'alerte « juste après le reset » est levée
                r["notes"][:] = [n for n in r["notes"] if not n.startswith("publiée juste après le reset")]
                levees.add(r["video_id"])
        gardees.append(r)
    for r in gardees:         # v18 : le Personal Record lève l'alerte pour toutes les runs de la même vidéo (awb-GlVIa7Q)
        if r["video_id"] in levees:
            r["notes"][:] = [n for n in r["notes"] if not n.startswith("publiée juste après le reset")]
    return gardees, precedentes


def controler_elements_recommandes(runs, week, config, dossier=None):
    """10/12 (Alexis, vidéo Debom jmCWHGC3sPs) : « Recommended Element » = les 2 éléments de faiblesse du boss de la semaine
    (`config.gb.faiblesses_boss[semaine]`). Lus par gabarits de forme sur >= 2 images archivées de l'écran Guild Boss de la vidéo
    (jamais sur la couleur d'un élément d'équipe) : si le couple lu est toujours le même et diffère de celui de la semaine, la vidéo est
    d'une autre semaine (rejet `semaine_precedente`, preuve d'écran citée). Retourne (runs gardés, [(run, détail)] écartés)."""
    import elements_recommandes
    semaine = (((config or {}).get("gb") or {}).get("faiblesses_boss") or {}).get(week) or {}
    attendus = semaine.get("elements")
    if not attendus or semaine.get("a_confirmer"):      # 24/12 : couple déduit de la notice, pas encore vu à l'écran : jamais de rejet
        return runs, []
    dossier = dossier or Path(__file__).resolve().parents[1] / "docs" / "essais" / "ocr"
    ecartees, rejet = [], {}
    for vid in sorted({r["video_id"] for r in runs if r.get("mode") == "gb"}):
        ok, lus, prv = elements_recommandes.verdict_video(elements_recommandes.preuves(dossier, vid), attendus)
        if ok is False:
            imgs = ", ".join(f"{n} (t={t:g} s)" for t, _, n in prv[:3])
            rejet[vid] = (f"Recommended Element lus {' + '.join(lus)} ≠ {' + '.join(sorted(attendus))} de la semaine {week} "
                          f"(preuve d'écran : {imgs}) : vidéo d'une autre semaine")
    gardes = []
    for r in runs:
        if r["video_id"] in rejet and r.get("mode") == "gb":
            ecartees.append((r, rejet[r["video_id"]]))
        else:
            gardes.append(r)
    return gardes, ecartees


# --- passage complet -----------------------------------------------------------

def _runs_titre_gb(runs, lectures, videos, rejetes, modes_classes, config):
    """v57 : une vidéo GB déjà lue (au moins une lecture) mais sans aucune run exploitable (RC de l'écran Results rejeté ou illisible)
    devient une ligne `a_verifier` portant le RC du titre : jamais « sûr » (pas de dégâts exacts), jamais supprimée sans trace."""
    if "gb" not in modes_classes:
        return []
    from scores import extraire
    avec_run = {r["video_id"] for r in runs}
    lues = {l["video_id"] for l in lectures if l.get("mode") == "gb"}
    sortie = []
    for vid in sorted(lues - avec_run - set(rejetes)):
        m = (videos or {}).get(vid) or {}
        ex = extraire(m.get("title", ""), "gb", config, "titre")
        if not isinstance(ex, dict) or not ex or not isinstance(ex.get("valeur"), int):
            continue
        base = next(l for l in lectures if l["video_id"] == vid and l.get("mode") == "gb")
        det = {"fallback_titre": True, "n_lectures": sum(1 for l in lectures if l["video_id"] == vid)}
        r = {**base, "score": ex["valeur"], "score_source": "titre", "exact": False, "confidence": "a_verifier", "damage": None,
             "detail": det, "notes": ["RC du titre seul : aucune lecture exploitable de l'écran Results (à vérifier, jamais sûr)"]}
        els = elements.elements_du_titre(m.get("title", ""), config)
        if len(els) == 1:      # élément du titre (une seule mention) : distingue cette run d'une autre vidéo du même joueur
            r["element"], r["element_source"] = els[0], "titre"
        r["_cle"] = cle_classement(r, config)
        sortie.append(r)
    return sortie


def calculer(week, d=None, config=None, horloge=None):
    """Recalcule tout le classement de `week`. Retourne un résumé pour le rapport."""
    d = d or Donnees()
    config = config or charger_config()
    instant = horloge or maintenant()
    meta = d.meta(week)
    if meta and meta.get("frozen"):
        mettre_a_jour_index(d)
        return {"gelee": True, "week": week}

    rejetes = d.tous_rejetes()
    runs = []
    modes_classes = config.get("modes_classement", ["poc", "bot", "hotm"])  # v3 : GB lu mais pas classé
    lectures_semaine = d.lectures(week)
    chrono_bot.noter_virgule_miniature(lectures_semaine)    # v35.1 : note ajoutée aux miniatures déjà stockées (sans relire la miniature)
    chrono_bot.appliquer_echecs_ecran(lectures_semaine)     # v35 : un écran BOT en échec de contrôle ne donne jamais un score
    chrono_bot.appliquer_phases_incompletes(lectures_semaine, config)     # v36 : phases incomplètes sans Play Time = borne basse, jamais un score
    lectures_semaine = coherence_gb.appliquer(lectures_semaine, config)   # v53 : RC <-> dégâts (conflit résolu, lecture hors courbe signalée)
    lectures_semaine = preuves_gb.appliquer(preuves_gb.enrichir_titres(lectures_semaine, d.videos(week), config), config)     # v54 (+ v56 : titres) : Results GB aux preuves convergentes (titre/images + courbe) : `sur`
    lectures_semaine = verifications.appliquer(lectures_semaine, verifications.charger())      # v54 : relevés manuels d'Alexis (datés)
    lectures_semaine = verifications.ajouter_images(lectures_semaine, verifications.charger_images(), d.videos(week))      # 10/12 : lignes « à vérifier » relevées sur images gardées (data/lectures_images.json)
    for lec in gb.appliquer_hud(lectures_semaine):  # v12 : dégâts provisoires du HUD attachés aux lectures GB
        if lec["video_id"] in rejetes or lec.get("score") is None or lec["mode"] not in modes_classes or (lec.get("detail") or {}).get("sans_score"):
            continue
        r = {**lec, "notes": list(lec.get("notes", []))}
        r["_cle"] = cle_classement(r, config)
        if r["mode"] == "poc" and elements.refonte_poc(week, config):
            if r["score_source"] in ("titre", "description", "sous-titres") and not (r.get("detail") or {}).get("poc_texte"):
                continue                    # v40 : ancienne lecture de dégâts du texte, plus un score (relire la semaine la remplace)
            if (r.get("detail") or {}).get("poc_texte") and not r["score"]:
                continue                    # v43 : borne basse 0 (« Tier 1 » sans %) : jamais un score ni une ligne (gardée dans _lectures.json)
            r["_refonte"] = True            # POC refonte du 19/11/2026 : règles de `config.poc_refonte`
        runs.append(r)
    runs.extend(_runs_titre_gb(runs, lectures_semaine, d.videos(week), rejetes, modes_classes, config))     # v57 : vidéo GB lue sans run exploitable = ligne « à vérifier » (RC du titre), jamais perdue
    videos_avant = {r["video_id"] for r in runs}

    runs = chrono_bot.reconcilier(runs)               # v34 : chronos BOT incomplets, lectures de plusieurs sources
    chrono_bot.appliquer_bornes_basses(runs, lectures_semaine)      # v36 : borne basse = contrôle des lectures provisoires, jamais un remplacement
    runs, saisons_prec = controler_saison_record(runs, week, config)
    runs, elements_autre_semaine = controler_elements_recommandes(runs, week, config)      # 10/12 : Recommended Element ≠ semaine = autre semaine
    runs, records_seuls = gb.attribuer_groupes(runs, {v: m.get('title', '') for v, m in d.videos(week).items()})      # v30 : le Personal Record ne classe plus aucune run
    runs, semaines_prec, alertes_semaine_bot = controler_semaine_bot(runs, week, config)
    runs, doublons = dedoublonner(runs, config)
    cles = sorted({r["_cle"] for r in runs if r["mode"] != "boi"})      # 31/12 : pas de boss de la semaine au BOI
    boss, non_controle, precedentes, runs = controler_boss(
        runs, cles, config, d.boss(semaine_precedente(week)))
    boss_prec = d.boss(semaine_precedente(week))
    for b in boss:                  # v24 : première semaine où ce libellé de boss est la référence (changement de saison)
        avant = next((p for p in boss_prec if p.get("classement") == b["classement"]
                      and boss_id(p["stage"], config) == boss_id(b["stage"], config)), None)
        b["premiere_semaine"] = (avant.get("premiere_semaine") or semaine_precedente(week)) if avant else week

    titres_v = {v: m.get("title", "") for v, m in d.videos(week).items()}      # v30 : éléments des runs (titre, chasseurs vus)
    db_hunters = {h["id"]: h.get("element") for h in d.lire("db/hunters.json", []) if isinstance(h, dict) and "id" in h}
    elements.annoter(runs, titres_v, config, db_hunters, elements.charger_builds(d.data, week))
    videos_semaine = d.videos(week)
    for r in runs:          # 23/12 : élément d'après les chapitres de la description (sépare les 2 runs ; ne suffit jamais à « sûr »)
        if r["mode"] == "gb" and not r.get("element") and elements._filmee(r):
            el = nb_runs.element_du_chapitre((videos_semaine.get(r["video_id"]) or {}).get("chapitres"), r.get("t"), r["score"], config)
            if el:
                r["element"], r["element_source"] = el, "chapitre"
    elements.controler_mode_titre(runs, titres_v, config)
    elements.controler_faiblesses(runs, week, config)      # v54 : élément hors des faiblesses du boss = autre semaine probable

    # Vidéos qui n'ont plus aucune run : rejetées (doublon / semaine précédente).
    rejected, processed = d.rejected(week), d.processed()
    restantes = {r["video_id"] for r in runs}
    motifs = {}
    for r, origine in doublons:
        motifs.setdefault(r["video_id"], ("doublon", origine, r))
    for r in precedentes:
        motifs.setdefault(r["video_id"], ("semaine_precedente", r["stage"], r))
    for r in semaines_prec:  # v9 : titre S<n>-<w> de la semaine précédente
        motifs.setdefault(r["video_id"], ("semaine_precedente", r["bot_season_week"], r))
    for r, detail_el in elements_autre_semaine:
        motifs.setdefault(r["video_id"], ("semaine_precedente", detail_el, r))
    for r in saisons_prec:
        motifs.setdefault(r["video_id"], ("semaine_precedente",
                                          f"Time Left in Season : {r['detail'].get('time_left')}", r))
    date = instant.astimezone(timezone.utc).date().isoformat()
    nouveaux_rejets, titres = [], d.videos(week)
    for vid, (raison, detail, r) in motifs.items():
        if vid in restantes or vid not in videos_avant:
            continue
        p = processed.get(vid, {})
        entree = {"video_id": vid, "channel_id": r["channel_id"], "title": titres.get(vid, {}).get("title", ""),
                  "published_at": r["published_at"], "mode_guess": r["mode"], "reason": raison,
                  "detail": detail, "last_tri": p.get("last_tri"), "date": date}
        if ajouter_rejet(rejected, entree):
            nouveaux_rejets.append(entree)
        if vid in processed:
            processed[vid].update(status="rejete", updated_at=date, pc_needed=False)

    # Lignes par classement.
    a_relire = {}           # 23/12 : vidéos dont les signaux contredisent le nombre de runs lues
    par_cle = defaultdict(lambda: defaultdict(list))
    for r in runs:
        par_cle[r["_cle"]][r["channel_id"]].append(r)
    fichiers = {}
    for cle, joueurs in par_cle.items():
        lignes = []
        for runs_j in joueurs.values():
            if cle == "poc" and any(r.get("_refonte") for r in runs_j):
                lignes.append(ligne_poc_refonte(runs_j, config, week))      # v40 : Rank Score, pas de somme des 2 équipes
                continue
            choix, sur, notes = ligne_joueur(runs_j, cle, config)
            if cle == "bot" and sur:
                mieux = bot_meilleur_non_confirme(choix[0], lectures_semaine)
                if mieux:
                    sur = False
                    notes.append(f"meilleur temps vu à l'écran mais non confirmé : {mieux['score']} ({mieux['video_id']})")
            annonce = meilleur_annonce_non_lu(runs_j, choix) if choix and not ligne_validee(choix) else None
            if annonce:
                sur = False
                notes.append(f"à vérifier : {NOTE_ANNONCE}{annonce['score']} ({annonce['video_id']})")
                a_relire[annonce["video_id"]] = f"{NOTE_ANNONCE}{annonce['score']}"
            if choix and choix[0]["mode"] == "gb" and not ligne_validee(choix):      # 23/12 : 1 ou 2 runs ? Toute contradiction est signalée, jamais tue
                contradictions = nb_runs.controler(choix, videos_semaine, lectures_semaine, config)
                if contradictions:
                    sur = False
                    notes += [f"à vérifier : {c}" for c in contradictions]
                    a_relire.update({r["video_id"]: " ; ".join(contradictions) for r in choix})
            if cle in non_controle:
                notes.append("boss non contrôlé")
            lignes.append(construire_ligne(choix, sur, notes, cle, week))
        fichiers[cle] = ordonner(lignes, lignes[0]["mode"])

    # Écriture : fichiers présents + anciens fichiers de classement devenus vides.
    dossier = d.data / "runs" / week
    anciens = set()
    if dossier.exists():
        anciens = {p.stem for p in dossier.glob("*.json") if not p.stem.startswith("_")}
    for cle in sorted(anciens | set(fichiers)):
        if cle in fichiers:
            d.ecrire(f"runs/{week}/{cle}.json", fichiers[cle])
        else:  # classement devenu vide (ou mode retiré du classement, ex. gb.json) : pas de fichier
            (dossier / f"{cle}.json").unlink()
    d.ecrire(f"runs/{week}/_boss.json", boss)
    if week == id_semaine(instant):         # relues d'office par le prochain passage daily d'un PC (pc_prioritaires)
        d.ecrire("priorite_auto.json", a_relire)
    regles_deduites.mettre_a_jour(d, week, d.lectures(week), date)     # v24 : éléments autorisés déduits des écrans
    d.ecrire(f"rejected/{week}.json", rejected)
    d.ecrire("processed.json", processed)

    # Chaînes des auteurs de runs (toute ligne de classement, toutes semaines, tout rang) : suivies
    # automatiquement (06/12, pipeline/chaines.py ; avant : rang non nul de cette semaine seulement).
    channels = d.channels()
    chaines.suivre_auteurs(d, date, channels)
    d.ecrire("channels.json", channels)

    a_verifier = [(cle, l) for cle, ls in fichiers.items() for l in ls if l["confidence"] != "sur"]
    alertes_boss = [f"{cle} : boss non contrôlé (< {config.get('boss_min_videos', 3)} vidéos)"
                    for cle in sorted(non_controle)]
    alertes_boss += [f"{r['_cle']} : {r['video_id']} boss différent ({r['stage']})"
                     for r in runs if any(n.startswith("boss différent") for n in r["notes"])]
    mettre_a_jour_index(d)
    return {"gelee": False, "week": week, "fichiers": {c: len(l) for c, l in fichiers.items()},
            "a_verifier": a_verifier, "rejets": nouveaux_rejets, "boss": boss,
            "alertes_boss": alertes_boss, "alertes_semaine_bot": alertes_semaine_bot,
            "records_seuls": [f"{v} : Personal Record seul : aucune run filmée" for v in records_seuls]}


if __name__ == "__main__":
    semaine = sys.argv[1] if len(sys.argv) > 1 else id_semaine(maintenant())
    res = calculer(semaine)
    if res["gelee"]:
        print(f"Semaine {semaine} gelée : rien à faire.")
    else:
        print(f"Semaine {semaine} : " + ", ".join(f"{c} {n}" for c, n in sorted(res["fichiers"].items()))
              + f" ; {len(res['a_verifier'])} à vérifier ; {len(res['rejets'])} rejet(s).")
