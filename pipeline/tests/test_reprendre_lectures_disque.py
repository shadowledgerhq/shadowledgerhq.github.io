import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import fusion_pc


def test_reprend_les_lectures_des_videos_inconnues_du_pc():
    memoire = [{"video_id": "a", "mode": "poc"}]
    disque = [{"video_id": "a", "mode": "poc"}, {"video_id": "kiyooo", "mode": "poc"}]
    assert fusion_pc.reprendre_lectures_disque(memoire, disque, {"a": {}}) == 1
    assert {l["video_id"] for l in memoire} == {"a", "kiyooo"}


def test_ne_ressuscite_pas_une_lecture_retiree_d_une_video_connue():
    memoire = []
    disque = [{"video_id": "a", "mode": "gb"}]
    assert fusion_pc.reprendre_lectures_disque(memoire, disque, {"a": {}}) == 0 and memoire == []
