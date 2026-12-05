"""05/12 : un Final Score hors `plausible_degats_gb` (« 6 » pour 37,5 T, « 90 696 962 246 » pour ≈ 45 T) est écarté, jamais retenu."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ocr_ecrans
from test_somme_gb import lire
from test_tri34 import CONFIG

CFG = {**CONFIG, "plausible_degats_gb": [10**12, 10**15]}


def test_final_score_trop_petit_ecarte():
    images = [lire(10 + k, final_score=90696962246, player_score=15 * 10**12, hunter_ranks=[26 * 10**12, 10**12, None, 3 * 10**11, 3 * 10**11, 10**11]) for k in range(4)]
    r = ocr_ecrans.fusionner_results(images, CFG)[0]
    assert r["damage"] is None and r["confidence"] != "sur"
    assert "Final Score implausible écarté : 90696962246" in r["notes"] and r["score"] == 190


def test_final_score_plausible_garde():
    ok = 37505021315659
    images = [lire(10, final_score=6), lire(11, final_score=ok), lire(12, final_score=ok)]
    r = ocr_ecrans.fusionner_results(images, CFG)[0]
    assert r["damage"] == ok and "compteur animé" in r["notes"]      # 6 = étape du compteur animé, pas un écart
