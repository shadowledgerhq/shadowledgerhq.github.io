"""06/12 : builds (étape 2) lancés automatiquement en fin de passage `daily`, sur UN seul PC (bloc `auto_pc` de pipeline/config/etape2.json).

Avant : `pc.py builds` n'était lancé par aucune tâche planifiée (aucun build depuis 2026-11-12). Le PC désigné (défaut : pc-boulot, 16 Go de RAM ;
le pc perso n'a que 4 Go) refait les builds de la semaine en cours au plus une fois toutes les `intervalle_h` heures, après sa lecture des vidéos.
Les vidéos déjà lues par ce PC sont dans son cache (`.cache_pc/`, v53) : aucune requête YouTube de plus ; sinon le téléchargement passe par le jeton
YouTube du réseau (un seul PC à la fois). Un échec n'interrompt jamais le passage daily. État local (non publié) : logs/builds_auto.json."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
ETAT = RACINE / "logs" / "builds_auto.json"
DEFAUT = {"actif": True, "pc": "pc-boulot", "intervalle_h": 8}


def config(cfg_etape2=None):
    if cfg_etape2 is None:
        try:
            cfg_etape2 = json.loads((RACINE / "pipeline" / "config" / "etape2.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cfg_etape2 = {}
    return {**DEFAUT, **(cfg_etape2.get("auto_pc") or {})}


def lire_etat(chemin=ETAT):
    try:
        return json.loads(Path(chemin).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def noter(instant, resume, chemin=ETAT):
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    Path(chemin).write_text(json.dumps({"dernier": instant.astimezone(timezone.utc).isoformat(), "resume": resume},
                                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def est_designe(nom_pc, cfg=None):
    """Ce PC est-il celui qui fait les builds ? (les autres renforts restent en lecture seule)."""
    cfg = cfg or config()
    return bool(cfg.get("actif")) and bool(nom_pc) and str(nom_pc).strip().lower() == str(cfg.get("pc", "")).strip().lower()


def a_faire(nom_pc, instant, cfg=None, etat=None):
    """(oui/non, raison). Oui si ce PC est désigné et si le dernier passage builds date de plus de `intervalle_h` heures."""
    cfg = cfg or config()
    if not cfg.get("actif"):
        return False, "builds automatiques désactivés (etape2.json > auto_pc.actif)"
    if not est_designe(nom_pc, cfg):
        return False, f"builds faits par {cfg.get('pc')}, pas par {nom_pc or 'ce PC'}"
    etat = lire_etat() if etat is None else etat
    try:
        dernier = datetime.fromisoformat(etat["dernier"]) if etat.get("dernier") else None
    except ValueError:
        dernier = None
    if dernier and instant - dernier < timedelta(hours=cfg.get("intervalle_h", 8)):
        return False, f"builds déjà faits le {dernier.isoformat(timespec='minutes')} (intervalle {cfg.get('intervalle_h')} h)"
    return True, "à faire"
