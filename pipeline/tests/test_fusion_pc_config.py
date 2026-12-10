import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fusion_pc


def test_fusion_lectures_sans_config():
    """Régression 09/12 : config None (appel par pousser_github.py) faisait planter pc_fin.reglages."""
    ecran = {"video_id": "v1", "mode": "gb", "score": None, "score_source": "debut-fin", "detail": {"ecran": "results"}, "t": 1}
    res = fusion_pc.fusionner("data/runs/2026-12-03/_lectures.json", [], [ecran])
    assert isinstance(res, list)


if __name__ == "__main__":
    test_fusion_lectures_sans_config(); print("ok")
