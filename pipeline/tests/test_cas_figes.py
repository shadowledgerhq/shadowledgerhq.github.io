"""23/12 : aucun succès de lecture ne peut disparaître sans alerte. `cas_figes.json` = images réelles lues avec succès ; chaque valeur doit
rester lue (CI : `.github/workflows/tests.yml`). Régénérer un fichier pour faire passer un test est interdit."""
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline"))
cv2 = pytest.importorskip("cv2")
import chiffres_gb
import chrono_gabarits
from donnees import charger_config

CONFIG = charger_config()
OCR = RACINE / "docs/essais/ocr"
CAS = json.loads((Path(__file__).parent / "cas_figes.json").read_text("utf-8"))


@pytest.mark.parametrize("cas", CAS["bot"], ids=[c["image"][:11] for c in CAS["bot"]])
def test_bot_toujours_lu(cas):
    lu = chrono_gabarits.lire_image(OCR / cas["image"], CONFIG)          # image absente = échec, jamais sauté
    assert lu, "écran non trouvé"
    assert [v[0] if v else None for v in lu["phases"]] == cas["phases"]
    assert lu["temps_jeu"][0] == cas["temps_jeu"]


@pytest.mark.parametrize("cas", CAS["gb"], ids=[c["image"][:11] for c in CAS["gb"]])
def test_gb_final_score_toujours_lu(cas):
    assert cas["final_score"] in chiffres_gb.candidats_image(OCR / cas["image"], CONFIG).get("final_score", [])
