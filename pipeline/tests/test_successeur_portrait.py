from pathlib import Path

import pytest

import chiffres_gb
from donnees import charger_config

IMAGE = Path(__file__).resolve().parents[2] / "docs/essais/ocr/3KMIQhfvYmg_recherche_223_gb_results.jpg"


def test_successor_lu_malgre_le_portrait():
    pytest.importorskip("cv2")
    lus = chiffres_gb.candidats_image(IMAGE, charger_config(), True)
    assert 15_470_667_710_294 in lus["successor_score"]
