"""v57 : une vidéo GB lue sans run exploitable devient une run « à vérifier » portant le RC du titre (jamais sûre)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import classement
from donnees import charger_config


def test_fallback_titre():
    cfg = charger_config()
    lectures = [{"video_id": "v1", "mode": "gb", "channel_id": "c", "channel_title": "X", "published_at": "2026-12-04T15:00:00Z",
                 "lang": "en", "score": None, "score_source": None, "exact": False, "confidence": "a_verifier", "detail": {}, "notes": [],
                 "damage": None, "t": 1}]
    videos = {"v1": {"title": "DRAGO DARK GB RUN AS F2P 198 RAGE"}}
    r = classement._runs_titre_gb([], lectures, videos, set(), ["gb"], cfg)
    assert len(r) == 1 and r[0]["score"] == 198 and r[0]["confidence"] == "a_verifier" and r[0]["element"] == "dark"
    assert classement._runs_titre_gb(r, lectures, videos, set(), ["gb"], cfg) == []


if __name__ == "__main__":
    test_fallback_titre(); print("ok")
