"""19/12 : l'alerte « régime prudent (anti-bot récent…) » n'est pas un blocage ; un vrai blocage ou une pause l'est."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tableau_bord as t


def _flag(monkeypatch, tmp_path, alertes):
    monkeypatch.setattr(t, "R", tmp_path, raising=False)
    (tmp_path / "data/pcs").mkdir(parents=True)
    (tmp_path / "data/pcs/pc-perso.json").write_text(json.dumps(
        {"pc": "pc-perso", "passage": "2026-12-18T10:00:00Z", "traitees": 1, "alertes": alertes}), encoding="utf-8")
    rows = t.journal_passages()
    return [r for r in rows if r["pc"] == "pc-perso"][0]["antibot"]


def test_regime_prudent_n_est_pas_un_blocage(monkeypatch, tmp_path):
    assert _flag(monkeypatch, tmp_path, ["régime prudent (anti-bot récent sur le réseau) : 2 vidéo(s) par passage"]) is False


def test_vrai_blocage_compte(monkeypatch, tmp_path):
    assert _flag(monkeypatch, tmp_path, ["X : 429 / anti-bot YouTube (not a bot), reportée au prochain passage"]) is True
