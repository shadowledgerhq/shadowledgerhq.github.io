"""06/12/2026 (Alexis, SNG) : une ligne GB n'est « sûre » que si CHAQUE run comptée a ses dégâts exacts
(somme Player's Score + Hunter Rank = Final Score, ou relevé d'Alexis). Sinon « à vérifier » avec la raison."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from classement import calculer, degats_exacts_gb
from test_classement import CONFIG, HORLOGE, T, W, lec, lire, preparer


def _run(vid, rc, dmg, exact=True, jour=13, element="dark", **kw):
    return lec(vid, "UCS", "gb", rc, jour=jour, damage=dmg, exact=exact, element=element, element_source="titre",
               detail={"damage_exact": True, "final_images": 10, **kw.pop("detail", {})}, **kw)


def test_sng_run_sans_degats_jamais_sure():
    """SNG (rKg3N0mbB1s) : run 1 RC 195 sans dégâts lus, run 2 RC 191 lue sur 10 images sans somme : ligne « à vérifier »."""
    d = preparer([_run("rKg", 195, None, exact=False, element="dark"),
                  _run("rKg", 191, 44962347304953, exact=False, element="fire", notes=["conflit de lecture : hunter_rank_6"],
                       detail={"final_images": 1})])
    calculer(W, d, CONFIG, HORLOGE)
    (l,) = lire(d, "gb")
    assert l["confidence"] == "a_verifier" and l["rank"] is None
    assert "dégâts exacts manquants run 1/2 (RC 195) : dégâts non lus" in l["notes"]
    assert "run 2/2 (RC 191) : Final Score lu (1 image) sans somme de contrôle (conflit de lecture : hunter_rank_6)" in l["notes"]
    assert [r["damage_exact"] for r in l["runs_detail"]] == [None, False]


def test_deux_runs_aux_degats_exacts_reste_sure():
    d = preparer([_run("a", 195, 50 * T, element="dark"), _run("b", 191, 45 * T, element="fire", jour=14)])
    calculer(W, d, CONFIG, HORLOGE)
    (l,) = lire(d, "gb")
    assert (l["confidence"], l["rank"], l["score"]["total"]) == ("sur", 1, 386)
    assert all(r["damage_exact"] for r in l["runs_detail"])


def test_une_run_exacte_et_une_non_controlee():
    d = preparer([_run("a", 175, 18 * T, element="fire"), _run("b", 172, 15 * T, exact=False, element="dark", jour=14, detail={"final_images": 1})])
    calculer(W, d, CONFIG, HORLOGE)
    (l,) = lire(d, "gb")
    assert l["confidence"] == "a_verifier" and "run 2/2 (RC 172)" in l["notes"] and "run 1/2" not in l["notes"].split("dégâts exacts manquants")[-1]


def test_raisons():
    assert degats_exacts_gb({"damage": None}) == (False, "dégâts non lus")
    assert degats_exacts_gb({"damage": 1, "exact": True, "detail": {"damage_exact": True}}) == (True, None)
    assert degats_exacts_gb({"damage": 1, "exact": False, "detail": {"damage_exact": True, "verifie_alexis": "2026-12-04"}}) == (True, None)
    assert degats_exacts_gb({"damage": 1, "exact": True, "detail": {"damage_source": "hud"}})[0] is False
    assert degats_exacts_gb({"damage": 1, "exact": False, "score_source": "record", "detail": {}})[0] is False
    ok, raison = degats_exacts_gb({"damage": 1, "exact": False, "notes": ["contrôle GB : somme 1 ≠ Final Score 2"], "detail": {}})
    assert not ok and "≠ Final Score" in raison
    # 06/12 (choix d'Alexis) : Final Score identique sur >= 2 images, sans autre valeur ni somme fausse = exact
    assert degats_exacts_gb({"damage": 7, "exact": False, "score_source": "debut-fin", "detail": {"final_images": 6, "votes": {"final_score": [[7, 6]]}}}) == (True, "exact : Final Score lu sur 6 images")
    assert degats_exacts_gb({"damage": 7, "exact": False, "score_source": "debut-fin", "detail": {"final_images": 4, "votes": {"final_score": [[7, 4], [8, 1]]}}})[0] is False
    assert degats_exacts_gb({"damage": 7, "exact": False, "score_source": "debut-fin", "notes": ["contrôle GB : somme 1 ≠ Final Score 7"], "detail": {"final_images": 4}})[0] is False
    assert degats_exacts_gb({"damage": 1, "exact": False, "detail": {"final_images": 1, "player_score": None}})[1] == \
        "Final Score lu (1 image) sans somme de contrôle (Player's Score illisible)"



def test_final_score_sur_plusieurs_images_note_visible():
    d = preparer([_run("z", 168, 11594437356343, exact=False, score_source="debut-fin",
                       detail={"final_images": 7, "votes": {"final_score": [[11594437356343, 7]]}})])
    calculer(W, d, CONFIG, HORLOGE)
    (l,) = lire(d, "gb")
    assert l["confidence"] == "sur" and "run 1/1 (RC 168) : exact : Final Score lu sur 7 images" in l["notes"]


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
