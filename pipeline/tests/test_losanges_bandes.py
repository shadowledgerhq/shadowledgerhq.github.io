"""24/12 (jPHESmPiuXQ) : téléphone large à bandes noires, losanges lus dans les zones mesurées pour ce cadre ; autre cadre = rien."""
from pathlib import Path

from PIL import Image

import elements_hud
from donnees import charger_config

OCR = Path(__file__).resolve().parents[2] / "docs" / "essais" / "ocr"


def test_cadre_mesure_lu():
    cfg = charger_config()["elements_hud"]
    for t in (460, 500):
        assert elements_hud.lire_losanges(OCR / f"jPHESmPiuXQ_tri4_{t}_gb_combat_incertain.jpg", cfg) == ["dark"] * 3


def test_cadre_non_mesure_jamais_lu():
    cfg = charger_config()["elements_hud"]
    im = Image.new("RGB", (1280, 720), "black")
    im.paste((150, 60, 220), (0, 130, 1280, 590))
    assert elements_hud.lire_losanges(im, cfg) == [None] * 3
