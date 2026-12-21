"""Rejets de vidéos (actualités, titre hors sujet, sans score), règle des sous-titres et annotation au gel — extrait de pc.py le 29/11
sans changement de comportement. `pc.py` ré-exporte ces noms (`pc.rejeter_actualites`, `pc.regle_sous_titres`…)."""
import tri1
from donnees import ajouter_rejet


def rejeter_actualites(d, week, vid, processed, lectures, jour):
    """v37 §3 : le tri 3 n'a vu aucun écran de jeu dans une vidéo marquée hors sujet ou longue sans score : rejected `actualites`
    (détail « actualités : aucun écran de jeu »), `processed.status` = `rejete`. Les lectures de la vidéo (miniature) sont retirées.
    Retourne les lectures restantes."""
    p, rejected, m = processed[vid], d.rejected(week), d.videos(week).get(vid, {})
    ajouter_rejet(rejected, {"video_id": vid, "channel_id": p["channel_id"], "title": m.get("title", ""),
                             "published_at": p["published_at"], "mode_guess": "/".join(p.get("modes", [])) or None,
                             "reason": "actualites", "detail": "actualités : aucun écran de jeu", "last_tri": 3, "date": jour})
    p.update(status="rejete", updated_at=jour, pc_needed=False, last_tri=max(p.get("last_tri", 0), 3))
    p.pop("hors_sujet_probable", None)
    d.ecrire(f"rejected/{week}.json", rejected)
    return [l for l in lectures if l["video_id"] != vid]


def rejeter_titre(d, week, vid, processed, lectures, jour, mot, quoi="autre jeu"):
    """v38 §2.3 : titre avec un mot de `config.rejet_titre.mots` (« mecharashi », autre jeu) et sans mot de `config.sla_mots` : rejected
    `hors_sujet_titre`, sans sous-titres ni images. Retourne les lectures restantes."""
    p, rejected, m = processed[vid], d.rejected(week), d.videos(week).get(vid, {})
    ajouter_rejet(rejected, {"video_id": vid, "channel_id": p["channel_id"], "title": m.get("title", ""),
                             "published_at": p["published_at"], "mode_guess": "/".join(p.get("modes", [])) or None,
                             "reason": "hors_sujet_titre", "detail": f"titre : « {mot} » ({quoi})", "last_tri": max(p.get("last_tri", 0), 1), "date": jour})
    p.update(status="rejete", updated_at=jour, pc_needed=False)
    p.pop("hors_sujet_probable", None)
    d.ecrire(f"rejected/{week}.json", rejected)
    return [l for l in lectures if l["video_id"] != vid]


def regle_sous_titres(d, week, processed, videos, lectures, config, jour, seulement=None):
    """v38 §6 : allègement des sous-titres. Parmi les vidéos en attente de sous-titres : (1) rejet `hors_sujet_titre` ; (2) marquage hors sujet
    refait ; (3) `pc.sous_titres` = `inutile` si la vidéo est marquée hors sujet OU a un score dans le titre, la description ou la miniature
    (rétabli si ces conditions disparaissent). Retourne (lectures, {avant, apres, inutiles, rejets}) : en attente avant / après la règle."""
    def attente():
        return [v for v, p in processed.items() if p.get("week") == week and p["status"] == "en_cours" and p.get("pc_needed")
                and (not seulement or v in seulement) and (p.get("pc") or {}).get("sous_titres") not in ("fait", "absent")]
    avant = len([v for v in attente() if (processed[v].get("pc") or {}).get("sous_titres") != "inutile"])
    rejets = 0
    for v in attente():
        mot = tri1.mot_rejet_titre((videos.get(v) or {}).get("title"), config)
        if mot:
            lectures = rejeter_titre(d, week, v, processed, lectures, jour, mot)
            rejets += 1
    for v in [v for v, p in processed.items() if p.get("week") == week and p["status"] == "en_cours" and (not seulement or v in seulement)]:
        mot = tri1.mot_autre_mode((videos.get(v) or {}).get("title"), config)      # 21/12 : aussi une vidéo déjà lue (plus rien en attente)
        if mot:
            lectures = rejeter_titre(d, week, v, processed, lectures, jour, mot, "autre mode du jeu")
            rejets += 1
    tri1.marquer_hors_sujet_semaine(processed, videos, lectures, week, config)
    inutiles = 0
    for v in attente():
        if config["pc"].get("regle_sous_titres", True) is False:           # interrupteur (tests de l'ancien comportement)
            break
        if (processed[v].get("hors_sujet_probable") or tri1.score_avant_sous_titres(lectures, v)
                or sans_mode(v, videos.get(v), processed[v], lectures, config)):      # v53 : sans mode, les sous-titres ne servent pas
            processed[v].setdefault("pc", {})["sous_titres"] = "inutile"
            inutiles += 1
        elif (processed[v].get("pc") or {}).get("sous_titres") == "inutile":
            processed[v]["pc"].pop("sous_titres")
            if not processed[v]["pc"]:
                processed[v].pop("pc")
    apres = len([v for v in attente() if (processed[v].get("pc") or {}).get("sous_titres") != "inutile"])
    return lectures, {"avant": avant, "apres": apres, "inutiles": inutiles, "rejets": rejets}


def rejeter_sans_score(d, week, jour):
    """Au gel (SPEC §6) : vidéo sans aucun score après le tri 4 -> rejected `pas_de_score`."""
    processed, lectures, rejected, titres = d.processed(), d.lectures(week), d.rejected(week), d.videos(week)
    avec_score = {l["video_id"] for l in lectures if l.get("score") is not None}
    n = 0
    for vid, p in processed.items():
        if p.get("week") == week and p["status"] == "en_cours" and (p.get("pc") or {}).get("tri4") == "fait" and vid not in avec_score:
            m = titres.get(vid, {})
            ajouter_rejet(rejected, {"video_id": vid, "channel_id": p["channel_id"], "title": m.get("title", ""),
                                     "published_at": p["published_at"], "mode_guess": "/".join(p.get("modes", [])) or None,
                                     "reason": "pas_de_score", "detail": "", "last_tri": 4, "date": jour})
            p.update(status="rejete", updated_at=jour, pc_needed=False)
            n += 1
    if n:
        d.ecrire(f"rejected/{week}.json", rejected)
        d.ecrire("processed.json", processed)
    return n


def annoter_non_verifies(d, week):
    """Au gel : les lignes seulement provisoires restent archivées, rank null, mention « non vérifié »."""
    dossier = d.data / "runs" / week
    for f in sorted(dossier.glob("*.json")):
        if f.stem.startswith("_"):
            continue
        lignes = d.lire(f"runs/{week}/{f.name}", [])
        for l in lignes:
            if l.get("confidence") != "sur" and "non vérifié" not in l.get("notes", ""):
                l["notes"] = (l["notes"] + "; " if l.get("notes") else "") + "non vérifié"
        d.ecrire(f"runs/{week}/{f.name}", lignes)


NOTE_SANS_MODE = "aucun mode dans le titre ni la description, aucun score dans le texte ni la miniature : vidéo non téléchargée"


def sans_mode(vid, meta, entree, lectures, config):
    """v53 (03/12) : filtre AVANT téléchargement. True si la vidéo n'a aucun indice de mode (mode_guess du titre et de la description,
    plus les mots-clés actuels sur le titre), aucun score lu dans le titre, la description, les sous-titres ou la miniature, n'a encore
    jamais été téléchargée (tri 3 pas fait, aucun écran de jeu vu) et ne fait l'objet d'aucune relecture demandée.
    Constat 2026-11-12 -> 2026-12-03 : 188 vidéos sans mode, 3 avec un score lu à l'image (dont 2 rattrapées depuis par les mots pt).
    Interrupteur : `config.pc.prefiltre.sans_mode` (défaut true) ; exceptions : `config.pc.prefiltre.chaines_toujours` (channel_id)."""
    from youtube import deviner_modes, filtrer_modes_actifs
    reg = (config.get("pc") or {}).get("prefiltre") or {}
    if reg.get("sans_mode", True) is False or not meta:
        return False
    pc = entree.get("pc") or {}
    if (pc.get("tri3") == "fait" or pc.get("ecran_jeu") or pc.get("forcer_tri4") or entree.get("relecture_manuelle")
            or entree.get("relecture_auto") or entree.get("channel_id") in (reg.get("chaines_toujours") or [])):
        return False
    modes = set(meta.get("mode_guess") or []) | deviner_modes(meta.get("title"), config)
    modes, _ = filtrer_modes_actifs(modes, config)
    if modes:
        return False
    return not (tri1.score_dans_le_texte(lectures, vid) or tri1.score_avant_sous_titres(lectures, vid))


def rejeter_sans_mode(d, week, vid, processed, lectures, jour):
    """Rejet `sans_mode` (v53) : ni sous-titres ni images. Retourne les lectures restantes."""
    p, rejected, m = processed[vid], d.rejected(week), d.videos(week).get(vid, {})
    ajouter_rejet(rejected, {"video_id": vid, "channel_id": p["channel_id"], "title": m.get("title", ""),
                             "published_at": p["published_at"], "mode_guess": None,
                             "reason": "sans_mode", "detail": NOTE_SANS_MODE, "last_tri": max(p.get("last_tri", 0), 2), "date": jour})
    p.update(status="rejete", updated_at=jour, pc_needed=False)
    p.pop("hors_sujet_probable", None)
    d.ecrire(f"rejected/{week}.json", rejected)
    return [l for l in lectures if l["video_id"] != vid]
