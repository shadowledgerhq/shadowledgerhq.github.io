"""Garde-fou des fiches internes (theorycraft, scripts) : `videos/<semaine>/<mode>/*.md`.

Origine : erreur du 05/12/2026 (Ahmad1195, qXP0zbsJjxw). Une couleur de HUD mal classée (violet Ténèbres lu « water ») a été
recopiée dans la fiche GB comme un fait (« équipe Eau au HUD »), puis a servi à écrire « la run peut dater du 26/11 » et à
déclasser la vidéo, alors qu'elle était publiée 6 h 38 après le reset. Deux règles (docs/contexte/03-etape1-classements.md) :
 1. AUTRE SEMAINE : une ligne qui dit qu'une vidéo de la semaine serait d'une autre semaine (« semaine précédente », « autre
    semaine », « peut dater du », « date du ») est une ERREUR si la vidéo citée (ID ou joueur) est publiée après le reset de la
    semaine, sauf si la ligne donne une preuve d'écran (« preuve : »).
 2. ÉLÉMENT LU SUR UNE IMAGE : une ligne qui attribue un élément « au HUD » / « à l'écran » doit le marquer « supposé »
    (« à vérifier » ailleurs sur la ligne ne suffit pas ; la couleur d'un losange n'est pas une preuve).
Usage : python3 pipeline/check_fiches.py [semaine…]  (sans argument : toutes). Code de sortie 1 s'il y a une erreur."""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
MOTS_AUTRE_SEMAINE = re.compile(r"semaine pr[ée]c[ée]dente|autre semaine|peut dater d|dater? du \d|date du \d", re.I)
MOTS_ELEMENT = r"(?:Eau|Ténèbres|Tenebres|Feu|Lumière|Lumiere|Vent|Water|Dark|Fire|Light|Wind)"
ELEMENT_IMAGE = re.compile(rf"{MOTS_ELEMENT}[^.;|]{{0,25}}(?:au HUD|à l'écran|sur l'image)|(?:au HUD|HUD)\s*:?\s*{MOTS_ELEMENT}", re.I)
EXCUSES_ELEMENT = re.compile(r"suppos|non confirm|calibr|était une erreur|erreur de lecture", re.I)
PREUVE = re.compile(r"preuve\s*:", re.I)


def reset_de_la_semaine(semaine, heure=1):
    """Reset du jeudi `semaine` (AAAA-MM-JJ) à `heure` h, heure de Paris, en UTC."""
    try:
        from zoneinfo import ZoneInfo
        d = datetime.fromisoformat(semaine).replace(hour=heure, tzinfo=ZoneInfo("Europe/Paris"))
    except Exception:
        d = datetime.fromisoformat(semaine).replace(hour=heure, tzinfo=timezone(timedelta(hours=1)))
    return d.astimezone(timezone.utc)


def publiee_apres_reset(published_at, semaine):
    """Vrai si la vidéo est publiée après le reset de `semaine` : elle ne peut pas montrer une run d'une semaine plus ancienne
    sans preuve d'écran (on ne rejoue pas une semaine finie)."""
    if not published_at:
        return False
    p = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
    return p >= reset_de_la_semaine(semaine)


def videos_de_la_semaine(semaine, racine=RACINE):
    """{clé: published_at} pour chaque vidéo de `data/runs/<semaine>/_lectures.json` ; clés = ID et nom de chaîne."""
    f = Path(racine) / "data" / "runs" / semaine / "_lectures.json"
    sortie = {}
    try:
        lectures = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return sortie
    for r in lectures:
        for cle in (r.get("video_id"), r.get("channel_title")):
            if cle and r.get("published_at"):
                sortie.setdefault(cle, r["published_at"])
    return sortie


def controler_texte(texte, semaine, videos):
    """[(n° de ligne, message)] des infractions aux règles 1 et 2."""
    erreurs = []
    for n, ligne in enumerate(texte.splitlines(), 1):
        if MOTS_AUTRE_SEMAINE.search(ligne) and not PREUVE.search(ligne):
            for cle, pub in videos.items():
                if cle in ligne and publiee_apres_reset(pub, semaine):
                    erreurs.append((n, f"« autre semaine » sans preuve d'écran pour {cle} (publiée {pub}, après le reset du {semaine})"))
                    break
        m = ELEMENT_IMAGE.search(ligne)
        if m and not EXCUSES_ELEMENT.search(ligne):
            erreurs.append((n, f"élément déduit d'une image sans « supposé » : « {m.group(0)} »"))
    return erreurs


def controler(semaines=None, racine=RACINE):
    sortie = []
    base = Path(racine) / "videos"
    for dossier in sorted(base.glob("20??-??-??")):
        if semaines and dossier.name not in semaines:
            continue
        videos = videos_de_la_semaine(dossier.name, racine)
        for f in sorted(dossier.glob("*/*.md")):
            for n, msg in controler_texte(f.read_text(encoding="utf-8"), dossier.name, videos):
                sortie.append(f"{f.relative_to(racine)}:{n} : {msg}")
    return sortie


if __name__ == "__main__":
    erreurs = controler(sys.argv[1:] or None)
    print("\n".join(erreurs) or "Fiches : aucune erreur.")
    sys.exit(1 if erreurs else 0)
