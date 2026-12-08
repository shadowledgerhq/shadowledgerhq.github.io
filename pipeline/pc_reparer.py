"""Auto-réparation du code d'un PC (05/12, crash « cannot import name 'raison_zero' » du pc boulot à 18h00).

Si le code ne s'importe plus (fichiers du pipeline mélangés entre deux versions), les fichiers de CODE (`pipeline/`, `outils-pc/`)
sont remis sur `origin/main` ; les données (`data/`) ne sont jamais touchées. Une note est laissée dans `logs/code_repare.txt` ;
le passage suivant la reprend en tête de son rapport (`- Code réparé : …`) puis l'efface.
Module sans dépendance au reste du pipeline : il doit s'importer même quand le reste est cassé."""
import os
import sous_processus  # noqa: F401  (décodage sûr des sorties d'outils, cf. sous_processus.py)
import subprocess
from datetime import datetime
from pathlib import Path

CHEMINS_CODE = ("pipeline", "outils-pc")
NOTE = Path("logs") / "code_repare.txt"
VARIABLE_RELANCE = "PC_CODE_REPARE"      # posée avant de relancer le passage : une seule réparation par passage


def _git(racine, *args):
    return subprocess.run(["git", *args], cwd=racine, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)


def reparer(racine, cause, run=_git):
    """`git fetch origin main` puis `git checkout origin/main -- pipeline outils-pc`. Renvoie True si le code a été remis."""
    if run(racine, "fetch", "origin", "main").returncode != 0:
        return False
    remis = [c for c in CHEMINS_CODE if run(racine, "checkout", "origin/main", "--", c).returncode == 0]
    if CHEMINS_CODE[0] not in remis:
        return False
    note = Path(racine) / NOTE
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(f"{datetime.now():%d/%m %H:%M} : {cause[:200]} -> code (pipeline, outils-pc) remis sur origin/main\n", encoding="utf-8")
    return True


def lire_note(racine, effacer=True):
    """Texte de la note de réparation laissée par `reparer` ou `reparer_code.bat` (None si aucune), effacée après lecture."""
    note = Path(racine) / NOTE
    try:
        texte = note.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None
    if effacer:
        try:
            note.unlink()
        except OSError:
            pass
    return " · ".join(l.strip() for l in texte.splitlines() if l.strip()) or None


def peut_relancer(env=None):
    return (env if env is not None else os.environ).get(VARIABLE_RELANCE) != "1"
