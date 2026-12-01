"""v20 : résolution des lectures GB contradictoires par la somme Player's Score + 6 Hunter Rank = Final Score."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ecrans
import ocr_ecrans
from test_gb import meta as meta_gb
from test_tri34 import CONFIG

OK = dict(player_score=1000, hunter_ranks=[500, 400, 300, 200, 100, 50], final_score=2550)


def lire(t, **ch):
    e = {**OK, "rage_count": 190, "play_time": "03:00", "t": t, "stage": None, **ch}
    return ecrans.lecture_gb_results(meta_gb("v1"), e, CONFIG)


def fusion(*images, config=CONFIG):
    return ocr_ecrans.fusionner_results(list(images), config)[0]


def cand(**ch):
    base = {"player_score": 1000, "final_score": 2550, **{f"hunter_rank_{k}": v for k, v in enumerate([500, 400, 300, 200, 100, 50], 1)}}
    base.update(ch)
    return {c: (v if isinstance(v, list) else [(v, 1)]) for c, v in base.items()}


def test_choix_parmi_les_valeurs_lues():
    r = ecrans.resoudre_par_somme(cand(player_score=[(1008, 1), (1000, 1)]))
    assert r[0]["player_score"] == 1000 and r[1] == "choisi par la somme"
    assert ecrans.resoudre_par_somme(cand(player_score=[(1008, 1), (1000, 1)], hunter_rank_1=[(500, 1), (508, 1)])) is not None   # 1 solution sur 4 combinaisons
    assert ecrans.resoudre_par_somme(cand(final_score=[(2558, 1), (2550, 1)]))[0]["final_score"] == 2550


def test_substitution_confondue_unique():
    r = ecrans.resoudre_par_somme(cand(hunter_rank_3=380))        # 3 8 0 lu au lieu de 300 : 0→8 confondu
    assert r and r[0]["hunter_rank_3"] == 300 and r[1] == "corrigé par la somme : hunter_rank_3 380→300"
    assert ecrans.resoudre_par_somme(cand(hunter_rank_3=380), confusions=False) is None


def test_rien_deviné():
    assert ecrans.resoudre_par_somme(cand(hunter_rank_3=311)) is None            # 1 et 3 ne se confondent pas ainsi : aucune correction
    assert ecrans.resoudre_par_somme({**cand(), "player_score": []}) is None


def test_fusion_conflit_resolu_par_la_somme():
    sans = fusion(lire(10, player_score=1008), lire(11, player_score=1000))     # égalité 1-1 : conflit
    assert sans["confidence"] == "sur" and sans["detail"]["player_score"] == 1000
    assert "choisi par la somme" in sans["notes"] and not any(n.startswith("conflit de lecture") for n in sans["notes"])
    desactive = {**CONFIG, "gb": {**CONFIG["gb"], "correction_somme": False}}
    off = fusion(lire(10, player_score=1008), lire(11, player_score=1000), config=desactive)
    assert off["confidence"] == "a_verifier" and "conflit de lecture : player_score" in off["notes"]


def test_fusion_correction_par_confusion_et_idempotence():
    img = [lire(10, hunter_ranks=[500, 400, 380, 200, 100, 50]), lire(11, hunter_ranks=[500, 400, 380, 200, 100, 50])]
    r = fusion(*img)
    assert r["confidence"] == "sur" and r["detail"]["hunter_ranks"][2] == 300 and "corrigé par la somme : hunter_rank_3 380→300" in r["notes"]
    again = fusion(r, lire(12, hunter_ranks=[500, 400, 380, 200, 100, 50]))
    assert again["confidence"] == "sur" and again["notes"].count("corrigé par la somme : hunter_rank_3 380→300") == 1


def test_lecture_deja_exacte_inchangee():
    r = fusion(lire(10), lire(11))
    assert r["confidence"] == "sur" and not any("par la somme" in n for n in r["notes"])
