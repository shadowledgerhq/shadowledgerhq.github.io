"""Pause anti-bot du PC : quand YouTube limite l'adresse (429 / « confirm you're not a bot »), chaque nouvelle tentative prolonge la limite.
Après un passage bloqué, le PC ne contacte plus YouTube pendant une pause qui s'allonge à chaque échec consécutif (config `pc.pause_antibot_h`,
0 h puis 2 h, 6 h, 12 h (v50, plafond). État dans `data/pc_pause_antibot.json` (poussé avec les données ; effacé dès qu'un passage, la sonde ou le test réussit).
Pendant la pause (v50) : un passage `daily` sonde l'adresse (1 requête `-F`) puis, si elle est refusée, travaille en mode dégradé (miniatures, titres, classement) ; un `weekly` travaille hors ligne (classement, gel, nouvelle semaine) ;
`builds` ne télécharge rien. `--ignorer-pause` (ou le test `ytdlp-test`) passe outre."""
import json
from datetime import datetime, timedelta
from pathlib import Path

from donnees import RACINE, ecrire_atomique
from semaine import PARIS, iso_utc, parse_iso

FICHIER_PAUSE = RACINE / "data" / "pc_pause_antibot.json"
HEURES_DEFAUT = (0, 2, 6, 12)        # v50 : plafond 12 h ; pendant la pause, le daily sonde puis travaille en mode dégradé


def lire(fichier=None):
    f = Path(fichier or FICHIER_PAUSE)
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except (OSError, ValueError):
        return {}


def jusqu_a(instant, fichier=None):
    """Fin de la pause (datetime aware) si elle est active à `instant`, sinon None."""
    etat = lire(fichier)
    try:
        fin = parse_iso(etat["jusqu_a"])
    except (KeyError, ValueError, TypeError):
        return None
    return fin if fin > instant else None


def declencher(instant, heures=None, fichier=None, raison="anti-bot YouTube"):
    """Après un échec anti-bot : pause de `heures[min(échecs, len) - 1]` h (échecs consécutifs +1). Retourne la fin de la pause.
    Un échec pendant une pause déjà active ne l'allonge pas."""
    heures = tuple(heures or HEURES_DEFAUT)
    etat = lire(fichier)
    actuelle = jusqu_a(instant, fichier)
    if actuelle:
        return actuelle
    n = int(etat.get("echecs") or 0) + 1
    fin = instant + timedelta(hours=heures[min(n, len(heures)) - 1])
    ecrire_atomique(Path(fichier or FICHIER_PAUSE), json.dumps({"jusqu_a": iso_utc(fin), "jusqu_a_paris": fin.astimezone(PARIS).strftime("%Y-%m-%d %H:%M"), "echecs": n, "declenchee": iso_utc(instant), "raison": raison},
                                                                  ensure_ascii=False, indent=1) + "\n")
    return fin


def lever(fichier=None):
    """Succès (passage ou test) : plus de pause, compteur d'échecs remis à zéro. True si un état existait."""
    f = Path(fichier or FICHIER_PAUSE)
    if f.exists():
        f.unlink()
        return True
    return False


def texte(fin):
    return f"{fin.astimezone(PARIS):%d/%m %H:%M} (heure de Paris)"
