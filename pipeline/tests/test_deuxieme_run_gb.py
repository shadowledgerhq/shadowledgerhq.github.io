"""23/12 (3KMIQhfvYmg, « RC: 405 » = 209 + 196) : un 2e écran Results de la même vidéo, non exact, ne disparaît pas derrière la run sûre."""
import classement

EXACTE = {"video_id": "v", "t": 490, "score": 196, "score_source": "video-complete", "damage": 68767970293934}


def run(**k):
    return {**EXACTE, "t": 218, "score": 209, "score_source": "debut-fin", **k}


def test_autre_ecran_results_compte():
    assert classement._autre_results(run(), [EXACTE])


def test_meme_ecran_hud_ou_autre_video_ignores():
    assert not classement._autre_results(run(t=500), [EXACTE])          # même écran
    assert not classement._autre_results(run(score=196), [EXACTE])      # même RC : doublon
    assert not classement._autre_results(run(damage=None), [EXACTE])    # pas un Results lu
    assert not classement._autre_results(run(video_id="w"), [EXACTE])
