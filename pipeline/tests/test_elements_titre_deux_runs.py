import elements
from donnees import charger_config


def test_deux_runs_un_seul_rc_cite_les_deux_elements_sont_associes():
    """25/12, qKZfD0KWuQY : « 水200+暗216RC » (Eau 200, Ténèbres 216)."""
    runs = [{"mode": "gb", "video_id": "v", "score": rc, "score_source": "video-complete", "notes": [], "detail": {}} for rc in (200, 216)]
    elements.annoter(runs, {"v": "蟻后/水200+暗216RC 274T Water200+Dark216 RC 274T"}, charger_config(), {})
    assert [r["element"] for r in runs] == ["water", "dark"]
