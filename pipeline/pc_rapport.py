"""Rapport d'un passage PC (blocs `_rapport_pc.md`, échec, résumé GB, en-tête d'état) — extrait de pc.py le 29/11 sans changement
de comportement. `pc.py` ré-exporte ces noms (`pc.signaler_echec`, `pc.entete_etat`, `pc.resume_gb`…)."""
import ordre_pc
import rapport_pc
from donnees import Donnees
from semaine import PARIS, id_semaine, semaine_precedente


def semaine_du_passage(passage, instant):
    courante = id_semaine(instant)
    return courante if passage == "daily" else semaine_precedente(courante)


def lignes_exports_deplaces(git):
    """v33 : note du bloc quand des fichiers d'`exports/` du PC ont été mis de côté pour que le pull réussisse."""
    f = tuple(getattr(git, "exports_deplaces", ()) or ())
    return [f"- Exports du PC déplacés dans exports/_local/ pour le pull (git) : {len(f)} fichier(s) : " + ", ".join(f[:5])] if f else []


def signaler_echec(passage, instant, cause, d=None, git=None, conflit_resolu=False, lancement=None):
    """Un passage qui n'aboutit pas (anti-bot, conflit git, JSON abîmé, crash, verrou refusé, passage interrompu) écrit quand même
    son bloc « Passage complet : non » + la cause dans `_rapport_pc.md` (jamais effacé) ; poussé si possible (v26, critère de gel
    n° 3). Retourne le bloc. Ne lève jamais : un échec de l'écriture ou du push ne masque pas l'erreur d'origine."""
    d = d or Donnees()
    week = semaine_du_passage(passage, instant)
    lignes = entete_etat(False, 0, 0, 0, [cause[:300]], lancement=lancement)
    if conflit_resolu or (git is not None and getattr(git, "conflit_resolu", False)):
        lignes.append("- Conflit git résolu automatiquement")
    lignes += lignes_exports_deplaces(git)
    bloc = rapport_pc.ecrire_bloc(d, week, f"pc-{passage}", instant, lignes)
    try:          # `_rapport.md` : même en-tête qu'avant (le passage GitHub suivant le remplace par le dernier bloc du PC)
        chemin = f"runs/{week}/_rapport.md"
        ancien = (d.data / chemin).read_text(encoding="utf-8") if (d.data / chemin).exists() else ""
        reste = ancien.split("\n", 2)[2] if ancien.count("\n") >= 2 and ancien.startswith("# ") else ""
        titre = f"# Rapport — semaine {week} — passage pc-{passage} — {instant.astimezone(PARIS).strftime('%Y-%m-%d %H:%M')} (Paris)"
        d.ecrire(chemin, "\n".join([titre, ""] + lignes + ["", reste]).rstrip() + "\n")
    except OSError:
        pass
    if git:
        try:
            git.pousser(f"données: passage PC {passage} interrompu")
        except Exception:
            pass          # le bloc reste dans data/ : le passage suivant le commite (`Git.tirer`)
    return bloc


def signaler_crash(passage, instant, erreur, d=None, git=None):
    """Plantage du passage (compatibilité) : bloc « Passage complet : non » + l'erreur."""
    return signaler_echec(passage, instant, f"crash : {type(erreur).__name__} : {str(erreur)[:200]}", d, git)


def bloquante(avert):
    """Avertissement d'une vidéo qui relève d'une erreur bloquante (exception pendant les images, ffmpeg) et non d'un simple report."""
    t = (avert or "").lower()
    return " : images : " in t or "ffmpeg" in t


def resume_gb(d, semaine, jour, maximum=5):
    """v33 : résumé lisible en tête du bloc : une ligne par vidéo GB traitée ce jour par le PC (Results lu ? RC, statut, groupe, motif
    principal si `a_verifier`). Au plus `maximum` lignes. Lit `processed.json` (`pc.date`, `pc.results_lus`) et `gb.json` (déjà recalculé)."""
    try:
        lignes_gb = d.lire(f"runs/{semaine}/gb.json", [])
    except Exception:
        lignes_gb = []
    traitees = [(v, p) for v, p in d.processed().items()
                if p.get("week") == semaine and "gb" in (p.get("modes") or []) and (p.get("pc") or {}).get("date") == jour]
    sortie = []
    for vid, p in traitees:
        lus = (p.get("pc") or {}).get("results_lus") or []
        ligne = next((l for l in lignes_gb if vid in (l.get("video_ids") or [l.get("video_id")])), None)
        results = f"Results lu ({lus[0][0]}-{lus[0][1]} s)" if lus else "aucun Results lu"
        if ligne is None:
            sortie.append(f"- Résumé GB : {vid} · {results} · pas classée")
            continue
        det = (ligne.get("runs_detail") or [{}])[0]
        motif = next((n for n in (ligne.get("notes") or "").split("; ") if n and not n.startswith(("lecture fusionnée", "boss non", "écart OCR"))), "")
        sortie.append(f"- Résumé GB : {vid} · {ligne.get('player')} · {results} · {ligne['score']['total']} RC {'sûr' if ligne['confidence'] == 'sur' else 'à vérifier'}"
                      + (f" · groupe {det['team']}" if det.get("team") else "") + (f" · {det['element']}" if det.get("element") else "")
                      + ("" if ligne["confidence"] == "sur" or not motif else f" · {motif}"))
    return sortie[:maximum] + ([f"- Résumé GB : … et {len(sortie) - maximum} autre(s) vidéo(s)"] if len(sortie) > maximum else [])


REPARATION = None      # 05/12 : note de `pc_reparer` (code remis sur origin/main avant ce passage), écrite en tête du rapport


def entete_etat(complet, traitees, restantes, a_traiter, bloquantes, relance=None, duree_min=None, top10=None, gel3=None, decisions=None, lancement=None, vide=False):
    """Lignes placées en tête du rapport poussé (SPEC §6, critère de gel n° 3). v29 : `top10` = nombre de vidéos candidates au
    top 10 encore en attente (ligne « Top 10 couvert », en tête) ; `gel3` = texte du critère de gel n° 3 (passages couverts)."""
    l = [ordre_pc.ligne_top10(top10, vide)] if top10 is not None else []
    l += [f"- **Passage complet : {'oui' if complet else 'non'}**"
         + ("" if complet else " (" + (" ; ".join(b.split(" : ")[0] if b.startswith("anti-bot") else b for b in bloquantes[:1]) if bloquantes else "vidéos restantes à traiter") + ")"),
         f"- Vidéos traitées ce passage : {traitees} · en_cours restantes : {restantes} (dont {a_traiter} à traiter par le PC)",
         "- Erreurs bloquantes : " + (" ; ".join(bloquantes) if bloquantes else "aucune")]
    if REPARATION:
        l.append(f"- Code réparé : {REPARATION}")
    if lancement:       # v42 : planificateur | manuel | relance (seul « planificateur » compte pour le critère de gel n° 3)
        l.append(f"- Lancement : {lancement}")
    if duree_min is not None:       # durée réelle du passage (horloge monotone, hors push final) ; budget : `pc.budget_minutes`
        l.append(f"- Durée du passage : {int(duree_min)} min")
    if relance:
        l.append(f"- Relance automatique : {relance}")
    if gel3:
        l.append(f"- Critère de gel n° 3 : {gel3}")
    if decisions is not None:       # [] = aucune vidéo concernée ce jour (ligne écrite quand même : absence ≠ oubli)
        l.append("- Téléchargements de décision (tri 3, vidéos hors sujet ou > 30 min) : "
                 + (" ; ".join(f"{v} {x['video_min']} min → {x['telechargement_s']} s" for v, x in decisions) or "aucun"))
    return l


def raison_zero(suivi, lues, ecartees, antibot, ctx=None):
    """05/12 : pourquoi un passage de renfort n'a rien lu, pour la note du PC et la page d'état (None si des vidéos ont été lues ou écartées).
    `suivi` : {file, verrouillees, laissees, anti_bot}. Distingue « rien à lire » (normal) de « du travail était là mais bloqué »."""
    if lues or ecartees:
        return None
    if suivi.get("laissees"):
        return "laissées aux renforts (ce PC ne lit qu'en secours)"
    if not suivi.get("file"):
        return "file vide (aucune vidéo à lire)"
    if suivi.get("anti_bot") or antibot:
        return "YouTube en pause ou occupé (anti-bot / jeton)"
    if suivi.get("verrouillees"):
        return f"{suivi['verrouillees']} vidéo(s) déjà prises par un autre PC"
    if ctx and ctx.get("budget"):
        return "budget de temps atteint"
    return "aucune vidéo lue (voir les alertes)"
