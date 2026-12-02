import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(autouse=True)
def _pause_antibot_temporaire(tmp_path_factory, monkeypatch):
    """La pause anti-bot (pc_pause.py) s'écrit dans data/ : jamais dans le vrai dépôt pendant les tests."""
    import pc_pause
    monkeypatch.setattr(pc_pause, "FICHIER_PAUSE", tmp_path_factory.mktemp("pause") / "pc_pause_antibot.json")
