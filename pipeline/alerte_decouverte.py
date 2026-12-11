"""Alerte « découverte YouTube muette » (11/12). Lit `derniere_decouverte` des _meta.json (semaine courante, sinon précédente).

  python3 pipeline/alerte_decouverte.py [--heures 6] [--maintenant ISO]

Code de sortie 1 et ligne « MUET » si la dernière découverte date de plus de N heures (ou n'existe pas). Le workflow
alerte-decouverte.yml ouvre alors une issue GitHub (visible, mail à Alexis) et la ferme au retour à la normale."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from semaine import id_semaine, maintenant, parse_iso, semaine_precedente  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent


def derniere(instant, data=RACINE / "data"):
    """Instant de la dernière découverte enregistrée, ou None."""
    w = id_semaine(instant)
    for semaine in (w, semaine_precedente(w)):
        f = data / "runs" / semaine / "_meta.json"
        if f.exists():
            der = json.loads(f.read_text(encoding="utf-8")).get("derniere_decouverte")
            if der:
                return parse_iso(der)
    return None


def age_heures(instant, data=RACINE / "data"):
    der = derniere(instant, data)
    return None if der is None else (instant - der).total_seconds() / 3600


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--heures", type=float, default=6)
    ap.add_argument("--maintenant")
    a = ap.parse_args()
    now = parse_iso(a.maintenant) if a.maintenant else maintenant()
    age = age_heures(now)
    if age is None or age > a.heures:
        print(f"MUET : dernière découverte {'inconnue' if age is None else f'il y a {age:.1f} h'} (seuil {a.heures:g} h)")
        sys.exit(1)
    print(f"OK : dernière découverte il y a {age:.1f} h")
