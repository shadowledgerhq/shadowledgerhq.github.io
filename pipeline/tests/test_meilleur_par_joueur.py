"""31/12 : un joueur qui republie dans la semaine n'a qu'une ligne, avec sa meilleure performance."""
import classement as C


def run(vid, mode, score, exact=True, element="fire"):
    return {"video_id": vid, "mode": mode, "score": score, "exact": exact, "element": element, "team": None,
            "published_at": "2026-12-31T10:00:00Z", "notes": []}


def test_gb_nouvelle_video_pas_encore_lue():
    old, new = run("a", "gb", 205), run("b", "gb", 207, exact=False)
    assert C.meilleur_annonce_non_lu([old, new], [old]) is new


def test_gb_total_de_deux_runs_et_autre_video_deja_lue_ignores():
    old = run("a", "gb", 197)
    total = run("b", "gb", 385, exact=False)
    lue = run("c", "gb", 190)
    titre_de_la_lue = run("c", "gb", 207, exact=False)
    assert C.meilleur_annonce_non_lu([old, total, lue, titre_de_la_lue], [old]) is None


def test_bot_temps_plus_court_seulement():
    old = run("a", "bot", 21.966)
    assert C.meilleur_annonce_non_lu([old, run("b", "bot", 21.0, exact=False)], [old]) is None
    mieux = run("c", "bot", 19.4, exact=False)
    assert C.meilleur_annonce_non_lu([old, mieux], [old]) is mieux


def test_boi_une_seule_performance(monkeypatch):
    monkeypatch.setattr(C.boi, "points", lambda r: r["points"])
    a, b = dict(run("a", "boi", 30, element="fire"), points=10), dict(run("b", "boi", 30, element="water"), points=20)
    assert C.choisir_runs([a, b], "boi") == ([b], True)
