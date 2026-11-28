"""Gabarit vidéo v2 (videos/GABARIT.md §4.1) : types `tableau` et `barres`, `timeline.rows[].run_index`, formats, exemples fictifs."""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline" / "video"))
import pytest
import rendu as R


def _retablir():
    R.W, R.H, R.VERT = 1920, 1080, False


def test_formats():
    assert R.formater(18354000, "rank_score", "fr") == "18 354 000" and R.formater(18354000, "rank_score", "en") == "18,354,000"
    assert R.formater(35.4, "pct", "fr") == "35,40 %" and R.formater(35.4, "pct", "en") == "35.40%"
    assert R.formater(332, "rc", "fr") == "332 RC" and R.formater(19.517, "chrono", "fr") == "19,517 s"
    assert R.formater(17.28e12, "degats", "fr") == "17,28 T" and R.formater(17.28e12, "degats", "en", exact=False) == "≈ 17.28 T"
    assert R.formater(4.5e9, "degats", "fr") == "4,50 B" and R.formater(None, "rc", "fr") == "—"


def test_run_index_choisit_la_run():
    runs = [{"run_index": 1, "events": "a"}, {"run_index": 2, "events": "b"}]
    assert R.choisir_run(runs)["events"] == "b" and R.choisir_run(runs, 1)["events"] == "a" and R.choisir_run(runs, 2)["events"] == "b"
    assert R.choisir_run([{"events": "x"}, {"events": "y"}], 1)["events"] == "x"          # sans champ run_index : position (1-based)
    with pytest.raises(SystemExit):
        R.choisir_run(runs, 3)


def test_charger_events_run_index(tmp_path):
    ev = lambda t: [{"t_run": t, "t_game": t, "hunter": "sjw", "slot": "sjw_skill_1"}]
    (tmp_path / "r.json").write_text(json.dumps({"runs": [{"run_index": 1, "events": ev(1.0)}, {"run_index": 2, "events": ev(2.0)}]}), encoding="utf-8")
    assert R.charger_events(str(tmp_path), {"file": "r.json", "run_index": 1})[0]["tg"] == 1.0
    assert R.charger_events(str(tmp_path), {"file": "r.json"})[0]["tg"] == 2.0           # défaut : la dernière


@pytest.mark.parametrize("mode", ["poc", "gb"])
@pytest.mark.parametrize("vertical", [False, True])
def test_exemples_fictifs_rendent_tableau_et_barres(mode, vertical):
    v = json.load(open(RACINE / "videos" / "_exemples" / mode / "video.json", encoding="utf-8"))
    assert "EXEMPLE FICTIF" in v["badge"]["fr"]
    R.W, R.H, R.VERT = (1080, 1920, True) if vertical else (1920, 1080, False)
    try:
        vus = set()
        for sc in v["scenes"]:
            if sc["type"] in ("tableau", "barres"):
                for lang in ("fr", "en"):
                    for t in (0.0, 1.0, sc["duration"] - 0.6):
                        im = R.SCENES[sc["type"]](v, sc, lang, t, {})
                        assert im.size == (R.W, R.H)
                vus.add(sc["type"])
        assert vus == {"tableau", "barres"}
    finally:
        _retablir()


def test_barres_segment_estime_et_zone_sure_verticale():
    sc = {"id": "b", "type": "barres", "duration": 8, "title": {"fr": "t", "en": "t"}, "axis_max": 100, "unit": "%", "narration": [],
          "rows": [{"label": "A", "segments": [{"value": 40, "label": {"fr": "vu", "en": "seen"}, "color": "ok"},
                                               {"value": 30, "label": {"fr": "estimé", "en": "est"}, "color": "warn", "est": True}], "total": {"fr": "70 %", "en": "70%"}}]}
    v = {"badge": {"fr": "x", "en": "x"}}
    R.W, R.H, R.VERT = 1080, 1920, True
    try:
        im = R.s_barres(v, sc, "fr", 7.0, {})
        zone_basse = im.crop((0, int(1920 * 0.8) + 10, 1080, 1920))      # rien dans les 20 % du bas (zone sûre) en dehors du fond
        assert zone_basse.getextrema() == ((11, 11), (13, 13), (23, 23))
    finally:
        _retablir()


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))


# --- vertical : zone sûre Réseaux (RESEAUX.md §4.1) : rien au-dessus de y = 130, à droite de x = 940, sous y = 1536 -------------------

def _fond_seul(im, box):
    return im.crop(box).getextrema() == ((11, 11), (13, 13), (23, 23))


@pytest.mark.parametrize("video", ["2026-11-12/bot", "_exemples/poc", "_exemples/gb"])
def test_vertical_zone_sure_toutes_scenes(video, monkeypatch):
    v = json.load(open(RACINE / "videos" / video / "video.json", encoding="utf-8"))
    monkeypatch.setattr(R, "has_cjk", lambda s: False)             # polices CJK absentes du cloud : seule la mise en page compte
    R.W, R.H, R.VERT = 1080, 1920, True
    try:
        vus = set()
        for sc in v["scenes"]:
            if sc["type"] in ("intro", "outro", "timeline") or sc["id"] not in v["vertical"]["scenes"]:      # logo (rsvg-convert), relevés de rotation, scènes absentes du clip vertical
                continue
            for lang in ("fr", "en"):
                im = R.SCENES[sc["type"]](v, sc, lang, sc["duration"] - 0.6, {})
                assert im.size == (1080, 1920)
                assert _fond_seul(im, (0, 0, 1080, 130)), (video, sc["id"], "au-dessus de y = 130")
                assert _fond_seul(im, (941, 130, 1080, 1300)), (video, sc["id"], "à droite de x = 940")
                assert _fond_seul(im, (0, 1536, 1080, 1920)), (video, sc["id"], "sous y = 1536")
            vus.add(sc["type"])
        assert "build" in vus and vus & {"classement", "tableau", "barres"}
    finally:
        _retablir()
