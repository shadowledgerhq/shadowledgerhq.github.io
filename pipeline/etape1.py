"""Passages GitHub Actions de l'étape 1 (docs/SPEC_ETAPE1.md §6).

  python3 pipeline/etape1.py daily  [--force] [--maintenant ISO]   recherche + tri 1 + classement + rapport
  python3 pipeline/etape1.py weekly [--force] [--maintenant ISO]   dernière recherche de la semaine écoulée
  python3 pipeline/etape1.py classement [--semaine AAAA-MM-JJ]     recalcul seul + rapport
  python3 pipeline/etape1.py relire [--semaine AAAA-MM-JJ]         relit les scores du texte avec les règles actuelles du tri 1,
                                                                   puis recalcule (descriptions : clé API requise)

Hors créneau (heure de Paris) ou passage du jour déjà fait : sort sans rien faire (sauf --force).
Passage « midi » (v43) : même travail que daily à 12:00 Paris (liste des vidéos du matin) ; ne marque PAS passages.daily (le garde-fou du PC reste sur le passage de 18:00).
Tri 2 (miniatures) : recadrages OCR [EN ATTENTE], les vidéos restent en_cours avec pc_needed.
Le commit est fait par le workflow, pas par ce script.
"""
import argparse
import sous_processus  # noqa: F401  (décodage sûr des sorties d'outils, cf. sous_processus.py)
import json
import os

import chaines
import classement
from donnees import Donnees, ajouter_rejet, charger_config
from semaine import (PARIS, bornes, dans_creneau, id_semaine, iso_utc, maintenant, parse_iso,
                     semaine_precedente)
from bot_saison import NOTE_CHALLENGE, lire_saison_semaine, titre_challenge
from hotm_ecran import lire_porte
import scores
from tri1 import candidats_en_chapitres, lectures_texte, marquer_hors_sujet, remplacer_lectures
from youtube import ApiYouTube, deviner_modes, recherche, retirer_faux_bot

JEUDI = 3


def rattrapage_du(meta, config, instant):
    """11/12 : crons GitHub abandonnés ou retardés de plusieurs heures (runs « success » arrivés hors créneau = sorties à vide).
    Vrai si la dernière découverte date de plus de `rattrapage_heures` (config) et que la semaine n'est pas gelée."""
    h = config.get("rattrapage_heures")
    if not h or meta.get("frozen"):
        return False
    local = instant.astimezone(PARIS)
    if local.weekday() == JEUDI and "01:00" <= local.strftime("%H:%M") <= "04:59":
        return False                         # fenêtre du passage hebdomadaire (gel)
    der = meta.get("derniere_decouverte")
    return not der or (instant - parse_iso(der)).total_seconds() > h * 3600


def ouvrir_semaine(d, week):
    meta = d.meta(week)
    if meta is None:
        debut, fin = bornes(week)
        meta = {"week": week, "start_utc": iso_utc(debut), "end_utc": iso_utc(fin),
                "frozen": False, "frozen_at": None, "passages": {}}
        d.ecrire(f"runs/{week}/_meta.json", meta)
    return meta


def passage_recherche(d, config, week, debut, fin, gelee, instant):
    resume = {"units": 0, "nouvelles": 0, "rejetees": 0, "provisoires": 0, "arret_quota": None,
              "erreurs": [], "non_geres": set()}
    cle = os.environ.get("YOUTUBE_API_KEY")
    if not cle:
        resume["erreurs"].append("YOUTUBE_API_KEY absente : recherche non faite")
        return resume
    chaines.suivre_auteurs(d, instant.astimezone(PARIS).date().isoformat())   # 06/12 : auteurs de runs suivis avant la recherche
    processed = d.processed()
    api = ApiYouTube(cle, config["quota_max_units"])
    r = recherche(api, debut, fin, config, d.channels(), set(processed) | d.tous_rejetes())
    resume.update(units=api.units, arret_quota=r["arret_quota"], erreurs=r["erreurs"])

    jour = instant.astimezone(PARIS).date().isoformat()
    videos, lectures, rejected = d.videos(week), d.lectures(week), d.rejected(week)
    rejets = list(r["rejets"])
    if gelee:
        rejets += [{"meta": m, "reason": "semaine_gelee", "detail": ""} for m in r["videos"].values()]
    for x in rejets:
        m = x["meta"]
        ajouter_rejet(rejected, {"video_id": m["video_id"], "channel_id": m["channel_id"],
                                 "title": m["title"], "published_at": m["published_at"],
                                 "mode_guess": "/".join(m["mode_guess"]) or None,
                                 "reason": x["reason"], "detail": x["detail"], "last_tri": 0,
                                 "date": jour})
        processed[m["video_id"]] = {"week": week, "channel_id": m["channel_id"],
                                    "published_at": m["published_at"], "first_seen": jour,
                                    "updated_at": jour, "last_tri": 0, "status": "rejete",
                                    "modes": m["mode_guess"], "pc_needed": False}
        resume["rejetees"] += 1
    if not gelee:
        for vid, m in r["videos"].items():
            nouvelles, non_geres = lectures_texte(
                m, [("titre", m["title"]), ("description", m["description"])], config)
            lectures = remplacer_lectures(lectures, vid, nouvelles, ("titre", "description"))
            resume["non_geres"] |= set(non_geres)
            resume["provisoires"] += len(nouvelles)
            videos[vid] = {k: v for k, v in m.items() if k != "description"}
            if scores.chapitres(m["description"]):          # 06/12 : chapitres gardés (écran Results cherché avant chaque changement)
                videos[vid]["chapitres"] = scores.chapitres(m["description"])
            processed[vid] = {"week": week, "channel_id": m["channel_id"],
                              "published_at": m["published_at"], "first_seen": jour,
                              "updated_at": jour, "last_tri": 1, "status": "en_cours",
                              "modes": m["mode_guess"], "pc_needed": True,
                              "regles": config.get("tri1_version")}
            if m["mode_guess"] == ["boi"]:      # 31/12 : aucun écran BOI calibré, rien à télécharger pour le PC
                processed[vid].update(status="termine", pc_needed=False)
            marquer_hors_sujet(processed[vid], m, lectures, config)      # v37 §2.3 : marquage seulement, jamais un rejet
            resume["nouvelles"] += 1
    d.ecrire(f"runs/{week}/_videos.json", videos)
    d.ecrire(f"runs/{week}/_lectures.json", lectures)
    d.ecrire(f"rejected/{week}.json", rejected)
    d.ecrire("processed.json", processed)
    return resume


def a_relire(d, config, week):
    """v8 §2.2 : vidéos `en_cours` de la semaine dont le tri 1 a été fait avec une version des règles plus
    ancienne que `config.tri1_version` (`processed[vid].regles`, absent = très ancien)."""
    version, processed = config.get("tri1_version") or 0, d.processed()
    return [v for v in d.videos(week) if processed.get(v, {}).get("status", "en_cours") == "en_cours"
            and (processed.get(v, {}).get("regles") or 0) < version]


def relire(d, config, week, api=None, ids=None):
    """Rejoue le tri 1 (score, semaine BOT, porte HOTM) des vidéos `en_cours` lues avec une version plus
    ancienne des règles (`a_relire`). Avec `api` : titre et description relus via videos.list (1 unité par
    50 vidéos), puis la vidéo est marquée `regles` = version courante. Sans `api` : titres seulement ; les
    lectures issues d'une description sont gardées (non rejouables hors ligne), marquées, et la vidéo reste
    à relire. Une lecture titre/description/sous-titres existante de la même vidéo et du même mode est
    remplacée. Retourne un résumé pour le rapport."""
    processed, videos, lectures = d.processed(), d.videos(week), d.lectures(week)
    ids = a_relire(d, config, week) if ids is None else ids
    descriptions, erreurs = {}, []
    if api:
        try:
            for i in range(0, len(ids), 50):
                r = api.appel("videos", part="snippet", id=",".join(ids[i:i + 50]))
                for it in r.get("items", []):
                    descriptions[it["id"]] = it.get("snippet", {}).get("description", "")
                    if scores.chapitres(descriptions[it["id"]]):
                        videos[it["id"]]["chapitres"] = scores.chapitres(descriptions[it["id"]])
                    if it.get("snippet", {}).get("title"):
                        videos[it["id"]]["title"] = it["snippet"]["title"]  # titre relu aussi
        except Exception as e:  # quota ou réseau : on continue avec ce qu'on a
            erreurs.append(f"relecture des descriptions interrompue : {e}")
    res = {"videos": len(ids), "changees": 0, "descriptions_relues": len(descriptions),
           "descriptions_non_relues": 0, "erreurs": erreurs}
    sources = ("titre", "description", "sous-titres")
    for vid in ids:
        textes = [("titre", videos[vid]["title"])]
        if vid in descriptions:
            textes.append(("description", descriptions[vid]))
        texte_v = " ".join(t for _, t in textes)
        # v50 (03/12) : modes recalculés avec les mots-clés actuels (ex. « Chefe da Guilda » = GB), ajoutés à ceux de la recherche
        modes_v = retirer_faux_bot(set(videos[vid].get("mode_guess") or []) | deviner_modes(texte_v, config), texte_v, config)      # v39 §3
        if modes_v != set(videos[vid].get("mode_guess") or []):
            videos[vid]["mode_guess"] = sorted(modes_v)
            if vid in processed:
                processed[vid]["modes"] = sorted(modes_v)
            res["modes_corriges"] = res.get("modes_corriges", 0) + 1
        nouvelles, _ = lectures_texte(videos[vid], textes, config)
        avant = [l for l in lectures if l["video_id"] == vid]
        modes_nouveaux = {n["mode"] for n in nouvelles}
        gardees = []
        for l in avant:
            src = l["score_source"]
            if (src == "titre" or (src == "description" and (vid in descriptions or l["mode"] in modes_nouveaux))
                    or (src == "sous-titres" and l["mode"] in modes_nouveaux)):
                continue  # remplacée par la relecture (priorité titre > description > sous-titres)
            if l["score_source"] == "description" and vid not in descriptions:
                if candidats_en_chapitres(l):  # chapitres : le score n'en est pas un, lecture retirée
                    res["chapitres_retires"] = res.get("chapitres_retires", 0) + 1
                    res["descriptions_non_relues"] += 1
                    continue
                if l["mode"] == "bot" and l["notes"] and l["notes"][0].startswith("score provisoire (description) : ") \
                        and not scores.chronos(l["notes"][0].split(" : ", 1)[1]):
                    res["descriptions_non_relues"] += 1       # v35 : « 10,000 » (virgule + 3 chiffres sans unité) n'est plus un chrono au BOT : lecture retirée
                    res["chronos_retires"] = res.get("chronos_retires", 0) + 1
                    continue
                res["descriptions_non_relues"] += 1
                if "description non relue (règles v3)" not in l["notes"]:
                    l["notes"].append("description non relue (règles v3)")
                # semaine BOT, challenge et porte HOTM viennent du titre : rejoués même sans relire la description
                if l["mode"] == "bot":
                    l["bot_season_week"] = lire_saison_semaine(videos[vid].get("title"), config)
                    if titre_challenge(videos[vid].get("title"), config) and NOTE_CHALLENGE not in l["notes"]:
                        l["notes"].append(NOTE_CHALLENGE)
                if l["mode"] == "hotm" and l.get("gate") is None:
                    porte = lire_porte(videos[vid].get("title") or "")
                    l["gate"] = porte["number"] if porte else None
            gardees.append(l)
        lectures = [l for l in lectures if l["video_id"] != vid] + gardees + nouvelles
        if json.dumps(avant, sort_keys=True) != json.dumps(gardees + nouvelles, sort_keys=True):
            res["changees"] += 1
    for vid in descriptions:  # lue avec la version courante des règles : plus à relire
        if vid in processed:
            processed[vid]["regles"] = config.get("tri1_version")
    for l in lectures:
        l.setdefault("bot_season_week", None)
        l.pop("bot_variant", None)  # v10 : champ supprimé
        l.setdefault("regles", None)  # v8 : champ présent partout (null = lue avant la v8)
    d.ecrire(f"runs/{week}/_lectures.json", lectures)
    d.ecrire(f"runs/{week}/_videos.json", videos)
    d.ecrire("processed.json", processed)
    return res


def ecrire_rapport(d, week, passage, instant, resume, res, alertes, entete=None):
    proc = [p for p in d.processed().values() if p.get("week") == week]
    compte = {s: sum(1 for p in proc if p["status"] == s) for s in ("en_cours", "termine", "rejete")}
    pc = sum(1 for p in proc if p["status"] == "en_cours" and p.get("pc_needed"))
    l = [f"# Rapport — semaine {week} — passage {passage} — "
         f"{instant.astimezone(PARIS).strftime('%Y-%m-%d %H:%M')} (Paris)", ""]
    if entete is None and not str(passage).startswith("pc-"):
        import rapport_pc      # v26 (critère de gel n° 3) : le passage GitHub recopie le dernier bloc du PC, sans toucher à _rapport_pc.md
        bloc = rapport_pc.dernier_bloc(d, week)
        entete = (["Dernier passage du PC (`_rapport_pc.md`, recopié) :", ""] + bloc) if bloc else ["Aucun passage du PC pour cette semaine (`_rapport_pc.md` absent)."]
    if entete:       # passage PC : complet oui/non, vidéos traitées/restantes, erreurs bloquantes (en tête du rapport)
        l += list(entete) + [""]
    if resume:
        l.append(f"- Quota : {resume['units']} unités"
                 + (f" (arrêt : {resume['arret_quota']})" if resume["arret_quota"] else ""))
        l.append(f"- Ce passage : {resume['nouvelles']} vidéo(s) nouvelle(s), "
                 f"{resume['rejetees']} rejetée(s), {resume['provisoires']} score(s) provisoire(s)")
        if resume["non_geres"]:
            l.append(f"- Modes non gérés [EN ATTENTE] : {', '.join(sorted(resume['non_geres']))}")
    l.append(f"- Semaine : {compte['en_cours']} en cours (dont {pc} pour le PC), "
             f"{compte['termine']} terminée(s), {compte['rejete']} rejetée(s)")
    if res.get("gelee"):
        l.append("- Semaine gelée : classement non recalculé.")
    else:
        l.append("- Classements : " + (", ".join(f"{c} {n}" for c, n in sorted(res["fichiers"].items()))
                                       or "aucun"))
        av = res["a_verifier"]
        l += ["", f"## À vérifier ({len(av)})"]
        for cle, x in av[:50]:
            l.append(f"- {cle} · {x['channel']} · {x['score']['total']} · {x['video_id']} · {x['notes']}")
        if len(av) > 50:
            l.append(f"- … et {len(av) - 50} autre(s)")
        l += ["", "## Alertes boss"] + [f"- {a}" for a in res["alertes_boss"] or ["rien"]]
        l += ["", "## Personal Record seul (v30)"] + [f"- {a}" for a in res.get("records_seuls") or ["rien"]]
        l += ["", "## Semaine BOT (titre S<n>-<w>)"] + [f"- {a}" for a in res.get("alertes_semaine_bot") or ["rien"]]
    erreurs = (resume["erreurs"] if resume else []) + alertes
    l += ["", "## Erreurs et alertes"] + [f"- {e}" for e in erreurs or ["rien"]]
    d.ecrire(f"runs/{week}/_rapport.md", "\n".join(l) + "\n")


def lancer(passage, instant, force=False, semaine=None, d=None, config=None):
    d, config = d or Donnees(), config or charger_config()
    alertes, resume = [], None
    if passage in ("daily", "midi", "weekly"):
        cr = config["creneaux"][passage]
        jour = JEUDI if passage == "weekly" else None
        rattrapage = False
        if not force and not dans_creneau(instant, cr["debut"], cr["fin"], jour):
            if passage == "weekly" or not rattrapage_du(ouvrir_semaine(d, id_semaine(instant)), config, instant):
                print(f"{passage} : hors créneau, rien à faire.")
                return
            rattrapage = True                # recherche faite hors créneau ; ne marque aucun passage (garde-fou du PC intact)
        courante = id_semaine(instant)
        week = courante if passage != "weekly" else semaine_precedente(courante)
        meta = ouvrir_semaine(d, week)
        aujourd_hui = instant.astimezone(PARIS).date().isoformat()
        if not force and not rattrapage and meta.get("passages", {}).get(passage) == aujourd_hui:
            print(f"{passage} : déjà fait aujourd'hui.")
            return
        debut, fin_semaine = bornes(week)
        fin = instant if passage != "weekly" else fin_semaine
        resume = passage_recherche(d, config, week, debut, fin, meta.get("frozen"), instant)
        a_refaire = [] if meta.get("frozen") else a_relire(d, config, week)
        if a_refaire and os.environ.get("YOUTUBE_API_KEY"):
            # v8 : vidéos lues avec une version plus ancienne des règles : tri 1 refait, titre et description relus
            r = relire(d, config, week, ApiYouTube(os.environ["YOUTUBE_API_KEY"], config["quota_max_units"]), a_refaire)
            alertes.append(f"tri 1 relu (règles v{config.get('tri1_version')}) : {r['changees']} vidéo(s) modifiée(s) sur {len(a_refaire)}")
            alertes += r["erreurs"]
            meta = d.meta(week)
        if passage != "weekly":
            prec = d.meta(semaine_precedente(week))
            if prec and not prec.get("frozen"):
                alertes.append(f"semaine {prec['week']} en attente de gel (passage PC hebdomadaire)")
        meta = d.meta(week)
        if not rattrapage:
            meta.setdefault("passages", {})[passage] = aujourd_hui
        if os.environ.get("YOUTUBE_API_KEY"):        # sans clé la recherche n'a pas eu lieu : ne compte pas
            meta["derniere_decouverte"] = iso_utc(instant)
        d.ecrire(f"runs/{week}/_meta.json", meta)
    else:
        week = semaine or id_semaine(instant)
        if passage == "relire":
            r = relire(d, config, week, ApiYouTube(os.environ["YOUTUBE_API_KEY"], config["quota_max_units"])
                       if os.environ.get("YOUTUBE_API_KEY") else None)
            alertes.append(f"tri 1 relu : {r['changees']} vidéo(s) modifiée(s) sur {r['videos']}")
            if r.get("chapitres_retires"):
                alertes.append(f"{r['chapitres_retires']} lecture(s) de description retirée(s) : candidats en chapitres (§2.2)")
            if r["descriptions_non_relues"]:
                alertes.append(f"{r['descriptions_non_relues']} lecture(s) de description non relue(s) "
                               "(YOUTUBE_API_KEY absente) : relancer avec la clé ou attendre le prochain passage daily")
            alertes += r["erreurs"]
    res = classement.calculer(week, d, config, instant)
    ecrire_rapport(d, week, passage, instant, resume, res, alertes)
    print((d.data / "runs" / week / "_rapport.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("passage", choices=["daily", "midi", "weekly", "classement", "relire"])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--maintenant", help="instant simulé, ISO 8601 (tests)")
    ap.add_argument("--semaine")
    a = ap.parse_args()
    lancer(a.passage, parse_iso(a.maintenant) if a.maintenant else maintenant(), a.force, a.semaine)
