"""Horaires attendus des passages des 3 PC (heure de Paris) : sert à repérer un PC muet. Lecture de pipeline/config/pc_horaires.json.
Un PC n'envoie un battement qu'au début d'un passage : « muet » = un passage attendu n'a pas donné signe (jamais « pas de nouvelles depuis X h »,
qui est normal entre deux passages du pc perso : 08h, 16h, 00h)."""
import json
from datetime import datetime, timedelta
from pathlib import Path

from semaine import PARIS

CONFIG = Path(__file__).resolve().parent / "config" / "pc_horaires.json"
JOURS = ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")


def charger(chemin=None):
    return json.loads(Path(chemin or CONFIG).read_text(encoding="utf-8"))


def _hm(texte):
    h, m = texte.split(":")
    return int(h), int(m)


def heures_du_jour(regle, jour):
    """Heures (HH:MM, triées) attendues pour la règle d'un PC un jour donné (`jour` : date de Paris)."""
    if "quotidien" in regle:
        j = JOURS[jour.weekday()]
        hs = [h for h in regle["quotidien"] if h not in (regle.get("retraits") or {}).get(j, [])]
        hs += (regle.get("ajouts") or {}).get(j, [])
        return sorted(set(hs))
    h0, _ = _hm(regle["de"])
    h1, _ = _hm(regle["a"])
    return [f"{h:02d}:00" for h in range(h0, h1 + 1, regle["pas_h"])]


def creneaux(regle, debut, fin):
    """Passages attendus (datetimes de Paris, avec fuseau) dans [debut, fin]."""
    sortie = []
    jour = debut.astimezone(PARIS).date() - timedelta(days=1)
    dernier = fin.astimezone(PARIS).date()
    while jour <= dernier:
        for h in heures_du_jour(regle, jour):
            hh, mm = _hm(h)
            c = datetime(jour.year, jour.month, jour.day, hh, mm, tzinfo=PARIS)
            if debut <= c <= fin:
                sortie.append(c)
        jour += timedelta(days=1)
    return sorted(sortie)


def prochain(regle, apres):
    """Prochain passage attendu strictement après `apres` (datetime avec fuseau)."""
    c = creneaux(regle, apres, apres + timedelta(days=3))
    return next((x for x in c if x > apres), None)


def manques(regle, vu, maintenant, tolerance_min=60, cfg_tolerance=None):
    """Passages attendus qui n'ont donné aucun signe : créneaux c avec `vu` < c - 10 min et c + tolérance < maintenant.
    `vu` et `maintenant` : datetimes avec fuseau (vu peut être None = jamais vu : on regarde les 24 dernières heures).
    Retourne la liste des créneaux manqués (du plus ancien au plus récent)."""
    tol = timedelta(minutes=cfg_tolerance if cfg_tolerance is not None else tolerance_min)
    depuis = (vu - timedelta(minutes=10)) if vu else maintenant - timedelta(hours=24)
    return [c for c in creneaux(regle, depuis, maintenant - tol) if not vu or c - timedelta(minutes=10) > vu]
