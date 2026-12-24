import classement


def test_couple_non_confirme_ne_rejette_rien():
    cfg = {"gb": {"faiblesses_boss": {"2026-12-24": {"elements": ["dark", "water"], "a_confirmer": True}}}}
    runs = [{"video_id": "x", "mode": "gb"}]
    assert classement.controler_elements_recommandes(runs, "2026-12-24", cfg) == (runs, [])
