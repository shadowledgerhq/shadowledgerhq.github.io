"""pipeline/video/script_md.py régénère à l'identique le script.md déjà versionné (videos/<semaine>/<mode>/)."""
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]


def test_script_md_identique_aux_fichiers_versionnes():
    jsons = sorted((RACINE / "videos").glob("*/*/video.json"))
    for j in jsons:
        with tempfile.TemporaryDirectory() as tmp:
            sortie = Path(tmp) / "script.md"
            subprocess.run([sys.executable, str(RACINE / "pipeline/video/script_md.py"), str(j), str(sortie)], check=True)
            versionne = j.parent / "script.md"
            if versionne.exists():          # exemples fictifs (`_exemples`) : script généré sans erreur, pas de fichier versionné
                assert sortie.read_text(encoding="utf-8") == versionne.read_text(encoding="utf-8"), j
