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


def test_reprend_la_lecture_d_ecran_d_un_autre_pc_sur_une_video_connue():
    """25/12 (vcY4EsrspDI) : lecture sûre du pc perso effacée par la copie en mémoire du pc boulot."""
    titre = {"video_id": "a", "mode": "bot", "t": None, "score": 22.029, "score_source": "titre", "confidence": "a_verifier", "detail": {}, "notes": []}
    ecran = dict(titre, t=50, score_source="video-complete", confidence="sur", exact=True)
    memoire = [titre]
    depart = {fusion_pc.cle_lecture(titre)}
    assert fusion_pc.reprendre_lectures_disque(memoire, [ecran], {"a": {}}, depart) == 1
    assert [l["confidence"] for l in memoire if l["t"] == 50] == ["sur"]


def test_une_lecture_presente_au_depart_puis_retiree_reste_retiree():
    ecran = {"video_id": "a", "mode": "bot", "t": 50, "score": 22.029}
    memoire = []
    assert fusion_pc.reprendre_lectures_disque(memoire, [ecran], {"a": {}}, {fusion_pc.cle_lecture(ecran)}) == 0 and memoire == []
