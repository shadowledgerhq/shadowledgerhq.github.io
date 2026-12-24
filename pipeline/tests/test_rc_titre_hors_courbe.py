"""24/12 (ZgvjmzmerXE) : Results « 213 » pour 162,87 T, courbe ≈ 211 : RC rejeté, écran entier perdu. RC égal au titre : gardé."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import coherence_gb  # noqa: E402
import pc_fin  # noqa: E402
from donnees import charger_config  # noqa: E402

CONFIG = charger_config()


def _ecran(rc):
    return {"video_id": "v", "mode": "gb", "score": rc, "damage": 162866400990092, "score_source": "video-complete",
            "detail": {}, "notes": []}


def _rc(monkeypatch, rc, titre):
    monkeypatch.setattr(coherence_gb, "calibrer", lambda *a: 0.0)
    monkeypatch.setattr(coherence_gb, "attendu", lambda *a: 211.3)
    existantes = [{"video_id": "v", "mode": "gb", "score": titre, "score_source": "titre"}]
    return pc_fin.rejeter_incoherents([_ecran(rc)], existantes, "v", CONFIG)[0]["score"]


def test_rc_du_titre_garde_hors_courbe(monkeypatch):
    assert _rc(monkeypatch, 213, 213) == 213


def test_rc_different_du_titre_toujours_rejete(monkeypatch):
    assert _rc(monkeypatch, 219, 213) is None
