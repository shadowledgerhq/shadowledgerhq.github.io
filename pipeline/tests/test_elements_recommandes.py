"""10/12 : lecture des Recommended Element par gabarits de forme et rejet « autre semaine » avec preuve d'écran (cas Debom jmCWHGC3sPs)."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline"))

import elements_recommandes as E  # noqa: E402

OCR = RACINE / "docs" / "essais" / "ocr"


def test_lecture_gabarits():
    assert E.lire(OCR / "jmCWHGC3sPs_balayage_93_gb_record.jpg") == ["fire", "water"]
    assert E.lire(OCR / "Z3_sgTPYl8Q_tri3_0_gb_record.jpg") == ["fire", "dark"]       # croissant violet : jamais « eau » (cas Ahmad1195)
    assert E.lire(OCR / "uFWycNAo25c_recherche_237_gb_record.jpg") == ["fire", "wind"]
    assert E.lire(OCR / "jmCWHGC3sPs_recherche_567_gb_results.jpg") is None          # pas l'écran d'accueil : rien lu


def test_verdict():
    p = E.preuves(OCR, "jmCWHGC3sPs")
    assert E.verdict_video(p, ["fire", "wind"])[0] is False
    assert E.verdict_video(p, ["fire", "water"])[0] is True
    assert E.verdict_video(p[:1], ["fire", "wind"])[0] is None                       # une seule image : jamais de rejet
    assert E.verdict_video([], ["fire", "wind"])[0] is None


if __name__ == "__main__":
    test_lecture_gabarits()
    test_verdict()
    print("ok")
