"""08/12 : un clip < 20 s sans score dans le texte est lu en dernier (jamais écarté) ; avec un score dans le texte, il garde son rang."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ordre_pc  # noqa: E402
import tri1  # noqa: E402


def test_clip_court_en_dernier(monkeypatch=None):
    d = SimpleNamespace(videos=lambda w: {"a": {"duration": "PT10S"}, "b": {"duration": "PT10M"}, "c": {"duration": "PT15S"}},
                        lectures=lambda w: [])
    orig = tri1.score_dans_le_texte
    tri1.score_dans_le_texte = lambda lec, v: v == "c"        # c : score dans le texte -> n'est pas écarté
    try:
        assert ordre_pc.derniers(d, "w", {}, ["a", "b", "c"]) == {"a"}
    finally:
        tri1.score_dans_le_texte = orig


if __name__ == "__main__":
    test_clip_court_en_dernier()
    print("ok")
