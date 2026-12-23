"""08/12 : vidéos prioritaires lues automatiquement par le prochain passage daily (aucune action manuelle).
Liste : pipeline/config/videos_prioritaires.json ; vidéos terminées : data/priorite_lues.json (poussé avec data/, donc vu par les autres PC)."""
import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config" / "videos_prioritaires.json"
LUES = "priorite_lues.json"
AUTO = "priorite_auto.json"     # 23/12 : écrit par classement.py (nombre de runs GB contredit par les signaux)


def lire_config(chemin=None):
    try:
        c = json.loads(Path(chemin or CONFIG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 1, []
    return c.get("version", 1), [v for v in c.get("videos", []) if isinstance(v, str)]


def a_lire(lues, chemin=None, auto=()):
    """Vidéos de la liste pas encore lues pour la version courante (`lues` : {id: version})."""
    version, videos = lire_config(chemin)
    videos = videos + list(auto or ())
    return [v for v in dict.fromkeys(videos) if (lues or {}).get(v) != version]


def terminees(ids, processed):
    """Parmi `ids`, celles dont la lecture est finie (terminée, rejetée, ou plus de passage PC requis)."""
    out = []
    for v in ids:
        p = processed.get(v) or {}
        if p.get("status") in ("termine", "rejete") or (p and not p.get("pc_needed", True) and p.get("status") != "en_cours"):
            out.append(v)
    return out
