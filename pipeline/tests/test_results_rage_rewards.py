"""09/12 : Results GB sous le popup « Rage Rewards » (LOST AJ ib33fX1kB_Q) reconnu ; un « Rage Rewards » seul reste exclu."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ocr_ecrans

TEXTE = open(Path(__file__).resolve().parents[2] / "docs/essais/ocr/libelles_inconnus/ib33fX1kB_Q_620.txt", encoding="utf-8").read()


def test_results_sous_popup_rage_rewards():
    assert ocr_ecrans.detecter(TEXTE) == "gb_results_partiel"


def test_rage_rewards_seul_inchange():
    assert ocr_ecrans.detecter("Rage Rewards") is None


def test_results_player_s_score_avec_apostrophe():
    """iveoZnBss6I t=252 : « Player's Score » (apostrophe) + « Hunter Rank » ; Results sans ligne Successor."""
    t = open(Path(__file__).resolve().parents[2] / "docs/essais/ocr/iveoZnBss6I_tri3_252.txt", encoding="utf-8").read()
    assert ocr_ecrans.detecter(t) == "gb_results_partiel"
