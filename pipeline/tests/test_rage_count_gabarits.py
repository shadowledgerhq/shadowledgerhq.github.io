"""09/12 : Rage Count du Results GB lu par gabarits sur les images gardées (tesseract ne le lisait pas)."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pytest

cv2 = pytest.importorskip("cv2")
import bandes_noires
import chiffres_gb

RACINE = Path(__file__).resolve().parents[2]
OCR = RACINE / "docs/essais/ocr"
CONFIG = json.load(open(RACINE / "pipeline/config/etape1.json", encoding="utf-8"))


def _lire(nom):
    png = OCR / nom
    cadre = bandes_noires.cadre_utile(str(png))
    modes = ("bords", "centre") if cadre else ("bords",)
    return {m: chiffres_gb.candidat_rage_count(str(png), CONFIG, cadre, m) for m in modes}


def test_lost_aj_195():
    assert _lire("ib33fX1kB_Q_recherche_627_gb_results_partiel.jpg")["bords"] == 195


def test_hs_retro_24_deux_chiffres():
    assert _lire("iveoZnBss6I_tri3_252.jpg")["bords"] == 24


def test_invincible_171_bandes_noires():
    assert 171 in _lire("DRrkqD-fOIw_recherche_340_gb_results_partiel.jpg").values()


def test_pas_de_compteur_sur_un_ecran_sans_results():
    assert _lire("DRrkqD-fOIw_recherche_350.jpg")["bords"] is None


def test_appliquer_zones_rc_gabarit_prime_sauf_plus_court():
    import ocr_ecrans
    e = {}
    ocr_ecrans._appliquer_zones(e, {"format_ok": True, "_rage_gabarits": 195}, CONFIG)
    assert e["rage_count"] == 195 and "RC lu par gabarits de chiffres (tesseract vide)" in e["notes_extra"]
    e2 = {"rage_count": 171}
    ocr_ecrans._appliquer_zones(e2, {"format_ok": True, "_rage_gabarits": 195}, CONFIG)
    assert e2["rage_count"] == 195            # 21/12 : les gabarits priment (0 confusion mesurée sur 115 images)
    e3 = {"rage_count": 177}
    ocr_ecrans._appliquer_zones(e3, {"format_ok": True, "_rage_gabarits": 7}, CONFIG)
    assert e3["rage_count"] == 177            # jamais une valeur plus courte (nombre coupé)


def test_lignes_a_verifier_images_jamais_sures():
    import verifications
    e = [{"video_id": "V", "mode": "gb", "score": 171, "final_score": 14667795754398, "damage_exact": True, "source": "image", "date": "2026-12-10"}]
    l = verifications.ajouter_images([], e, {"V": {"channel_id": "C", "channel_title": "T", "published_at": "2026-12-08T17:30:13Z"}})
    assert l[0]["confidence"] == "a_verifier" and l[0]["exact"] is False and l[0]["published_at"] == "2026-12-08T17:30:13Z"
    assert "relevé sur image par Claude" in l[0]["notes"][0]
    # la lecture du pipeline prime : pas de doublon
    assert len(verifications.ajouter_images([{"video_id": "V", "score": 5, "score_source": "video-complete"}], e)) == 1
