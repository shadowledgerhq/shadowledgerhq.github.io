"""Planification des relances du PC (Planificateur de tâches Windows) et veille — extrait de pc.py le 28/11 sans changement de comportement.
`pc.py` ré-exporte ces noms (`pc.programmer_relance`, `pc.relance_manquee`, `pc.programmer_report`, `pc.empecher_veille`…)."""
import json
import sous_processus  # noqa: F401  (décodage sûr des sorties d'outils, cf. sous_processus.py)
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from donnees import RACINE
from semaine import PARIS


FICHIER_RELANCE = RACINE / "logs" / "relance.json"
NOM_TACHE_RELANCE = "ShadowLedger PC relance"


def planifier_windows(quand, commande_bat, nom=NOM_TACHE_RELANCE):
    """Tâche ponctuelle du Planificateur de tâches (PowerShell, indépendant de la langue de Windows) : `quand` = datetime
    naïf (heure de Paris = heure du PC) ; la tâche lance `lancer_pc.bat daily relance`. Retourne None ou le message d'erreur."""
    if sys.platform != "win32":
        return "planification possible seulement sous Windows"
    bat = str(commande_bat).replace("'", "''")
    ps = (f"$a = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument '/c \"{bat}\" daily relance'; "
          f"$t = New-ScheduledTaskTrigger -Once -At ([datetime]'{quand:%Y-%m-%dT%H:%M:%S}'); "
          "$s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
          "-MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 6); "
          f"Register-ScheduledTask -TaskName '{nom}' -Force -Action $a -Trigger $t -Settings $s | Out-Null")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return None if r.returncode == 0 else (r.stderr or r.stdout or "").strip()[-300:]


HORAIRES_PLANIFIES = ((0, 0), (8, 0), (16, 0))     # passages quotidiens du pc perso (05/12) ; mercredi 22:00 (au lieu de 00:00) non listé : une relance qui le croise est décalée par le verrou ; le weekly (jeudi 01:00) est à part
PROXIMITE_MIN = 45


def passage_planifie_proche(quand, horaires=HORAIRES_PLANIFIES, minutes=PROXIMITE_MIN):
    """Heure (HH:MM) du passage planifié à moins de `minutes` de `quand` (datetime naïf de Paris), sinon None."""
    for h, m in horaires:
        for jour in (-1, 0, 1):
            p = quand.replace(hour=h, minute=m, second=0, microsecond=0) + timedelta(days=jour)
            if abs((p - quand).total_seconds()) < minutes * 60:
                return f"{h:02d}:{m:02d}"
    return None


def programmer_relance(instant, jour, planifier=None, fichier=None, delai_h=2, horaires=HORAIRES_PLANIFIES, fin=None):
    """Anti-bot : une seule relance par soir (`jour` = date de Paris du passage), 2 h plus tard. Retourne un texte pour le
    rapport : heure de la relance, ou la raison pour laquelle il n'y en a pas.
    28/11 (Tâche planifiée) : si un passage planifié tombe à moins de 45 min de l'heure de relance (19:30 -> 21:30 = passage de 21:30), la relance
    est avancée à mi-chemin (20:30) ; si l'heure de mi-chemin est aussi trop proche d'un passage planifié, pas de relance (et la « une par jour » n'est pas consommée).
    29/11 (Tâche planifiée) : l'heure se calcule aussi à partir de la FIN du passage (`fin`, ≥ 30 min après) : un passage de 103 min qui finit à 21:14 ne
    laisse plus une relance programmée à 20:30, pendant qu'il tourne encore."""
    fichier = Path(fichier or FICHIER_RELANCE)
    try:
        etat = json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {}
    except (OSError, ValueError):
        etat = {}
    # BOITE 27/11 (Tâche planifiée) : seule une relance programmée par un passage du SOIR (dès 18:00 Paris) compte dans la limite ;
    # celle du weekly de 01:15 (relance 03:15) ne doit pas empêcher la relance du soir du même jour.
    deja = etat.get("jour") if etat.get("soir") else None
    soir = instant.astimezone(PARIS).hour >= 18
    if deja == jour:
        return "aucune (une relance anti-bot a déjà été programmée aujourd'hui) : prochain passage normal"
    depart = instant.astimezone(PARIS).replace(tzinfo=None, second=0, microsecond=0)
    plancher = (fin.astimezone(PARIS).replace(tzinfo=None, second=0, microsecond=0) + timedelta(minutes=30)) if fin else depart
    quand, note = max(depart + timedelta(hours=delai_h), plancher), "2 h après le passage"
    if fin and quand == plancher:
        note = "30 min après la fin du passage"
    proche = passage_planifie_proche(quand, horaires)
    if proche:
        quand, note = max(depart + timedelta(hours=delai_h / 2), plancher), f"à mi-chemin : un passage planifié a lieu à {proche}"
        autre = passage_planifie_proche(quand, horaires)
        if autre:
            return f"aucune (passage planifié à {autre}, à moins de {PROXIMITE_MIN} min de la relance) : prochain passage normal"
    err = (planifier or planifier_windows)(quand, RACINE / "pipeline" / "pc" / "lancer_pc.bat")
    if err:
        return f"non programmée ({err})"
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps({"jour": jour, "a": quand.isoformat(), "soir": soir}), encoding="utf-8")
    return f"{quand:%d/%m/%Y %H:%M} (relance anti-bot, {note} ; une par jour)"


def relance_manquee(instant, fichiers, max_h=2):
    """Relance (tâche ponctuelle) lancée trop longtemps après son heure (PC éteint, relance de nuit) : texte du bloc « Relance annulée », sinon None.
    L'heure prévue = la plus récente des heures programmées (`a`, heure de Paris) antérieure à l'instant, dans `relance.json` / `report.json`."""
    maintenant_ = instant.astimezone(PARIS).replace(tzinfo=None)
    prevues = []
    for f in fichiers:
        try:
            a = datetime.fromisoformat(json.loads(Path(f).read_text(encoding="utf-8")).get("a"))
        except (OSError, ValueError, TypeError):
            continue
        if a <= maintenant_:
            prevues.append(a)
    if not prevues:
        return None
    a = max(prevues)
    if maintenant_ - a > timedelta(hours=max_h):
        return f"prévue à {a:%d/%m %H:%M}, lancée à {maintenant_:%d/%m %H:%M} (plus de {max_h} h de retard)"
    return None


FICHIER_REPORT = RACINE / "logs" / "report.json"


def programmer_report(instant, jour, planifier=None, fichier=None, delai_min=30, maximum=2):
    """v42 : passage daily lancé avant le passage GitHub du jour : relance 30 min plus tard, 2 fois au plus par soir. Retourne le texte du bloc."""
    fichier = Path(fichier or FICHIER_REPORT)
    try:
        etat = json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {}
    except (OSError, ValueError):
        etat = {}
    n = etat.get("n", 0) if etat.get("jour") == jour else 0
    if n >= maximum:
        return f"aucune ({maximum} relances déjà programmées ce soir) : prochain passage normal"
    quand = (instant.astimezone(PARIS) + timedelta(minutes=delai_min)).replace(tzinfo=None, second=0, microsecond=0)
    err = (planifier or planifier_windows)(quand, RACINE / "pipeline" / "pc" / "lancer_pc.bat")
    if err:
        return f"non programmée ({err})"
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps({"jour": jour, "n": n + 1, "a": quand.isoformat()}), encoding="utf-8")
    return f"{quand:%d/%m/%Y %H:%M} (relance {n + 1} sur {maximum})"


def empecher_veille():
    """28/11 : le passage du 27/11 a duré 666 min (PC en veille au milieu d'une vidéo : l'horloge continue, le budget de 100 min ne
    s'applique qu'au réveil). Windows : demande au système de ne pas se mettre en veille tant que le processus tourne (l'écran peut
    s'éteindre) ; levée automatiquement à la fin du processus. Sans effet ailleurs. Retourne True si la demande est faite."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        return bool(ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED))
    except Exception:
        return False


def reporter_relance_verrou(maintenant, planifier=None, fichier=None, delai_min=30, maximum=3):
    """29/11 (Tâche planifiée) : une relance qui trouve le verrou pris (un autre passage tourne) se décale de `delai_min` min au lieu d'être perdue
    (`maximum` reports). Retourne le texte pour le journal."""
    fichier = Path(fichier or FICHIER_RELANCE)
    try:
        etat = json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {}
    except (OSError, ValueError):
        etat = {}
    n = int(etat.get("reports_verrou") or 0)
    if n >= maximum:
        return f"relance abandonnée ({maximum} reports déjà : verrou toujours pris)"
    quand = maintenant.astimezone(PARIS).replace(tzinfo=None, second=0, microsecond=0) + timedelta(minutes=delai_min)
    err = (planifier or planifier_windows)(quand, RACINE / "pipeline" / "pc" / "lancer_pc.bat")
    if err:
        return f"relance non reportée ({err})"
    etat.update({"a": quand.isoformat(), "reports_verrou": n + 1})
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(etat), encoding="utf-8")
    return f"relance reportée à {quand:%H:%M} (verrou pris, report {n + 1} sur {maximum})"
