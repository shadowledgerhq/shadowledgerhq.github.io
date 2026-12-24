"""24/12 (Kalem) : run ténèbres 213 (dégâts exacts, à vérifier) masquée par la run lumière 197 sûre d'une autre vidéo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import classement  # noqa: E402
from donnees import charger_config  # noqa: E402

CONFIG = charger_config()


def _run(vid, rc, element, deg, confiance, exact):
    return {"video_id": vid, "mode": "gb", "score": rc, "element": element, "element_source": "ecran", "damage": deg,
            "exact": exact, "confidence": confiance, "team": None, "t": 250, "published_at": "2026-12-21T15:42:53Z",
            "score_source": "debut-fin", "detail": {"damage_exact": True}, "notes": []}


def test_deux_videos_deux_elements():
    a = _run("a", 197, "light", 74657604797099, "sur", True)
    b = _run("b", 213, "dark", 162866400990092, "a_verifier", False)
    choix, sur, _ = classement.ligne_joueur([a, b], "gb", CONFIG)
    assert sorted(r["score"] for r in choix) == [197, 213]
    assert not sur


def test_meme_element_inchange():
    a = _run("a", 197, "dark", 74657604797099, "sur", True)
    b = _run("b", 213, "dark", 162866400990092, "a_verifier", False)
    choix, sur, _ = classement.ligne_joueur([a, b], "gb", CONFIG)
    assert [r["score"] for r in choix] == [197]
    assert sur
