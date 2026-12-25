import pytest

import gb
import pc_lecture


def run(vid, rc, deg):
    return {"video_id": vid, "channel_id": "c", "mode": "gb", "score": rc, "damage": deg, "score_source": "debut-fin",
            "detail": {"damage_exact": True}, "notes": [], "team": None}


def record(total, rc, n=2):
    return {"channel_id": "c", "score": 174, "team": 2, "detail": {"total_score_affiche": total, "total_rage_count": rc, "challenge_count": n}}


A, B = run("a", 177, 23569751735622), run("b", 174, 19214284839609)


def test_somme_exacte_attribue_les_deux_groupes():
    sortie = gb.groupes_par_somme([A, B], [record(42784036575231, 351)])
    assert [r["team"] for r in sortie] == [1, 2]


def test_rien_sans_egalite_exacte():
    for x in (record(42784036575232, 351), record(42784036575231, 350), record(42784036575231, 351, 1)):
        assert [r["team"] for r in gb.groupes_par_somme([A, B], [x])] == [None, None]


def test_zones_image_un_peu_moins_large_que_16_9():
    z = pc_lecture._zones_etroites({"joueur": [0.1, 0.2, 0.1, 0.1], "final": [0.3, 0.9, 0.2, 0.05]}, 0.98)
    assert z["joueur"][1] < 0.2 and z["final"][1] > 0.9 - 0.01


def test_bande_centrale_d_un_short_vertical(tmp_path):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    img = np.zeros((1920, 1080, 3), np.uint8)
    img[656:1264] = 255
    f = tmp_path / "a.png"
    cv2.imwrite(str(f), img)
    sortie = cv2.imread(pc_lecture._bande_centrale(f))
    assert sortie.shape[:2] == (1080, 1920) and sortie.mean() > 250
