import relire_images as r


def lec(rc, conf):
    return {"mode": "gb", "score_source": "debut-fin", "score": rc, "damage": 10803279145793, "confidence": conf, "detail": {}}


def test_une_relecture_ne_defait_pas_une_lecture_sure():
    avant = [lec(164, "sur")]
    assert r.garder_les_sures(avant, [lec(184, "sur")]) is avant
    assert r.garder_les_sures(avant, [lec(164, "a_verifier")]) is avant


def test_une_relecture_qui_ameliore_est_gardee():
    apres = [lec(164, "sur")]
    assert r.garder_les_sures([lec(164, "a_verifier")], apres) is apres
