"""Recalcul du classement après une poussée de lectures (workflow classement-lectures.yml, 05/12).

Les PC de renfort (lycée, boulot) poussent `_lectures.json` et `processed.json` sans recalculer le classement
(pc.py : réservé au principal). Sans ce recalcul, une relecture faite à 20h n'apparaissait dans `gb.json`
qu'au passage suivant du pc perso (00:00) ou de GitHub (18:00).
Usage : python3 pipeline/classement_lectures.py <fichier modifié> ...   (sans argument : semaine en cours)
Semaines gelées : rien (classement.calculer). Aucun appel YouTube. Le commit est fait par le workflow."""
import re
import sys

import etape1
from semaine import id_semaine, maintenant

MOTIF = re.compile(r"^data/runs/(\d{4}-\d{2}-\d{2})/_lectures\.json$")


def semaines_touchees(fichiers, courante):
    """Semaines dont `_lectures.json` a changé ; `processed.json` seul -> semaine en cours. Triées, sans doublon."""
    semaines = {m.group(1) for f in fichiers if (m := MOTIF.match(f.strip()))}
    if not semaines and any(f.strip() == "data/processed.json" for f in fichiers):
        semaines.add(courante)
    return sorted(semaines)


def main(fichiers):
    instant = maintenant()
    semaines = semaines_touchees(fichiers, id_semaine(instant)) if fichiers else [id_semaine(instant)]
    for w in semaines:
        print(f"== classement {w}")
        etape1.lancer("classement", instant, semaine=w)
    if not semaines:
        print("Aucune lecture modifiée : rien à recalculer.")


if __name__ == "__main__":
    main(sys.argv[1:])
