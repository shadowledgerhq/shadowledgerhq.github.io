import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(autouse=True)
def _pause_antibot_temporaire(tmp_path_factory, monkeypatch):
    """La pause anti-bot (pc_pause.py) s'écrit dans data/ : jamais dans le vrai dépôt pendant les tests."""
    import pc_pause
    monkeypatch.setattr(pc_pause, "FICHIER_PAUSE", tmp_path_factory.mktemp("pause") / "pc_pause_antibot.json")


@pytest.fixture(autouse=True)
def _passe_dense_fin_desactivee(request, monkeypatch):
    """v55 : la passe dense de fin de vidéo (pc_fin) ajoute des images ; les tests existants comptent les images : désactivée sauf dans test_v55."""
    if request.module.__name__.endswith("test_v55_fin_video"):
        return
    import pc_fin
    monkeypatch.setattr(pc_fin, "fin_a_lire", lambda *a, **k: False)
