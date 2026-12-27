import hud_bot


def _h(c, p, e):
    return {"chronos": {c}, "phases": {p}, "ecarts": {e}}


def test_somme_record_plus_ecart_sur_deux_images():
    lus = [(370, _h(33.253, 33.253, 5.85)), (371, _h(33.253, 33.253, 5.85))]
    assert hud_bot.temps_de_la_run(lus, 27.403) == (33.253, [370, 371])


def test_une_seule_image_ou_somme_fausse_ne_prouve_rien():
    assert hud_bot.temps_de_la_run([(370, _h(33.253, 33.253, 5.85))], 27.403) == (None, [])
    assert hud_bot.temps_de_la_run([(370, _h(33.253, 33.253, 5.851)), (371, _h(33.253, 33.253, 5.851))], 27.403) == (None, [])


def test_instants_et_record_affiche():
    l = {"mode": "bot", "t": 330, "detail": {"phases": [10.0, 18.9, 27.403], "play_time": 36, "par_t": [330, 331, 384, 525, 579, 580]}}
    assert hud_bot.instants(l) == [330, 384, 525, 579]
    assert hud_bot.record_affiche(l) == 27.403
    l["detail"]["play_time"] = 27
    assert hud_bot.record_affiche(l) is None
