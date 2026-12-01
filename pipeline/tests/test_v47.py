"""SPEC_ETAPE1 v47 : Goal Progress recalculé sur les équipes (POC) ; somme GB : RC stable ≥ 2 images, boss non contrôlé."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ecrans
import ocr_ecrans
import poc_palier as P
from test_gb import meta as meta_gb
from test_tri34 import CONFIG
from test_v40 import valeurs, META

ZL = dict(tier=17, rank_score=16_575_136, goal_progress=7.91, team_pct=[24.49, 33.02])      # _zl4GIpVhXY : 57,51 % lu « 7,91 »


def test_goal_recalcule_cas_zl4():
    e, note = P.recalculer_goal(valeurs(**ZL))
    assert note == "Goal Progress recalculé sur les équipes" and e["goal_progress"] == 57.51 and P.controles(e)[0]
    assert P.controles(valeurs(**ZL))[0] is False                      # sans recalcul : (a) et (b) échouent


def test_goal_illisible_recalcule_et_refus():
    e, note = P.recalculer_goal(valeurs(**{**ZL, "goal_progress": None}))
    assert note and e["goal_progress"] == 57.51
    _, n = P.recalculer_goal(valeurs(**{**ZL, "rank_score": 16_000_000}))        # (a) faux avec la somme des équipes : refus
    assert n is None
    _, n = P.recalculer_goal(valeurs(**{**ZL, "player": 1}))                      # (c) faux : refus
    assert n is None
    _, n = P.recalculer_goal(valeurs(**{**ZL, "team_pct": [24.49, None]}))        # équipe non lue : refus
    assert n is None
    _, n = P.recalculer_goal(valeurs(tier=17, rank_score=17_000_000))             # déjà cohérent : rien
    assert n is None


def test_lecture_poc_avec_goal_recalcule():
    lec = ecrans.lecture_poc_palier(META, {**valeurs(**ZL), "t": 10}, CONFIG)
    assert "Goal Progress recalculé sur les équipes" in lec["notes"] and lec["detail"]["goal_progress"] == 57.51
    assert lec["detail"]["v40_sur"] and not lec["detail"].get("sans_score")      # le `sûr` final exige encore 2 images (vote)


OK = dict(player_score=1000, hunter_ranks=[500, 400, 300, 200, 100, 50], final_score=2550)


def lire(t, **ch):
    e = {**OK, "rage_count": 190, "play_time": "03:00", "t": t, "stage": None, **ch}
    return ecrans.lecture_gb_results(meta_gb("v1"), e, CONFIG)


def test_somme_exige_rc_sur_deux_images():
    # deux images mais le RC n'est lu que sur l'une : valeur choisie par la somme -> a_verifier
    une = ocr_ecrans.fusionner_results([lire(10, player_score=1008), lire(11, player_score=1000, rage_count=None)], CONFIG)
    assert une == [] or une[0]["confidence"] == "a_verifier"
    deux = ocr_ecrans.fusionner_results([lire(10, player_score=1008), lire(11, player_score=1000)], CONFIG)[0]
    assert deux["confidence"] == "sur" and "choisi par la somme" in deux["notes"] and "boss non contrôlé" in deux["notes"]
    assert deux["notes"].count("boss non contrôlé") == 1
