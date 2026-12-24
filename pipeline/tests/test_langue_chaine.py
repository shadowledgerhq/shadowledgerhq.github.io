import json
from pathlib import Path

import pc_lecture

CFG = json.loads((Path(__file__).resolve().parents[1] / "config" / "etape1.json").read_text(encoding="utf-8"))["pc"]["images"]


def test_werad_titre_anglais_client_coreen():
    meta = {"video_id": "3a8eTdCS2YY", "channel_id": "UCQtYfW7nKdHB0GIVUfVhx4A", "lang": "en", "mode_guess": ["gb"],
            "title": "Ant_Dark_243T_221RC_Optimization"}
    assert "kor" in pc_lecture.langues_ocr(meta, CFG).split("+")
    assert "kor" not in pc_lecture.langues_ocr({**meta, "channel_id": "autre"}, CFG).split("+")
