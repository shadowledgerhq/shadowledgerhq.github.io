"""SPEC_ETAPE2 v11 : HOTM retiré ; top 10 mixte POC dans l'ordre palier / Goal Progress / Rank Score."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import builds


def _poc(vid, total, tier, but, rank=None, conf="a_verifier"):
    return {"video_id": vid, "run_id": f"x-{vid}", "rank": rank, "confidence": conf, "notes": "",
            "score": {"total": total, "unit": "rank_score"}, "runs_detail": [{"tier": tier, "goal_progress": but}]}


def _selection(lignes, mode="poc"):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "data" / "runs" / "2026-11-19"
        d.mkdir(parents=True)
        (d / f"{mode}.json").write_text(json.dumps(lignes), encoding="utf-8")
        (d / "hotm-gate-3.json").write_text(json.dumps([_poc("H", 1, 1, 1)]), encoding="utf-8")     # HOTM arrêté : ignoré
        return builds.modes_du_top("2026-11-19", Path(tmp), {"top": 10, "builds_provisoires": True})


def test_poc_meme_palier_goal_progress_avant_rank_score():
    """2 lignes, même palier : le Goal Progress le plus haut passe devant, même avec un Rank Score plus bas."""
    sel = _selection([_poc("A", 18_500_000, 19, 50.0), _poc("B", 18_400_000, 19, 60.0)])
    assert [l["video_id"] for _, l in sel] == ["B", "A"]


def test_poc_palier_avant_goal_et_classee_gardee():
    sel = _selection([_poc("A", 17_990_000, 18, 99.0, 1, "sur"), _poc("B", 18_100_000, 19, 10.0)])
    assert [l["video_id"] for _, l in sel] == ["B", "A"] and sel[1][1]["rank"] == 1 and sel[0][1]["line_provisional"]


def test_hotm_ignore():
    assert all(m != "hotm" and not m.startswith("hotm") for m, _ in _selection([_poc("A", 1_000_000, 1, 0.0)]))


def test_config_sans_hotm():
    cfg = builds.charger_config()
    assert "hotm" not in cfg["onglets"] and "hotm_sans_sjw" not in cfg["onglets"] and "hotm" not in cfg["zones"] and "hotm_sans_sjw" not in cfg["zones"]
    assert "proof" not in builds.CLES and "preuve" not in cfg["libelles"] and cfg["spec_version"] == 17


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("OK")
