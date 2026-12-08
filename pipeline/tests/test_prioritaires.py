import json, sys, tempfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pc_prioritaires as P

def test_a_lire_et_terminees():
    with tempfile.TemporaryDirectory() as t:
        c = pathlib.Path(t) / "c.json"
        c.write_text(json.dumps({"version": 2, "videos": ["a", "b", "a"]}))
        assert P.a_lire({}, c) == ["a", "b"]
        assert P.a_lire({"a": 2}, c) == ["b"]
        assert P.a_lire({"a": 1, "b": 2}, c) == ["a"]
        assert P.a_lire({}, pathlib.Path(t) / "absent.json") == []
    assert P.terminees(["a", "b", "c", "d"], {"a": {"status": "termine"}, "b": {"status": "en_cours", "pc_needed": True},
                                              "c": {"status": "rejete"}}) == ["a", "c"]

def test_config_reelle():
    assert P.a_lire({}) == ["DRrkqD-fOIw", "ib33fX1kB_Q"]
