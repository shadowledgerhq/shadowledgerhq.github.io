"""23/12 : « écran absent » jamais conclu sans balayage complet ; une ligne sûre perdue est signalée."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc_preuve_fin
import rapport_non_sures


def test_balayage_coupe_n_est_pas_marque_fait():
    pc = {}
    assert not pc_preuve_fin.balayage_fini(pc, "balayage_bot", False)
    assert "balayage_bot" not in pc and pc["balayage_bot_incomplet"] == 1


def test_balayage_coupe_deux_fois_abandonne_mais_reste_note_incomplet():
    pc = {}
    pc_preuve_fin.balayage_fini(pc, "balayage_bot", False)
    pc_preuve_fin.balayage_fini(pc, "balayage_bot", False)
    assert pc["balayage_bot"] and pc["balayage_bot_incomplet"] == 2


def test_balayage_complet_efface_la_coupure():
    pc = {"balayage_poc_incomplet": 1}
    assert pc_preuve_fin.balayage_fini(pc, "balayage_poc", True)
    assert pc == {"balayage_poc": True}


class _Outils:
    cfg = {"images": {"ffmpeg": "ffmpeg"}}

    def __init__(self):
        self.cmd = None

    def _lancer(self, cmd, timeout):
        self.cmd = cmd
        Path(cmd[-1]).write_bytes(b"x")


def test_planche_couvre_la_toute_fin(tmp_path):
    o = _Outils()
    assert pc_preuve_fin.planche_fin(o, "v.mp4", 300.0, "abc", dossier=tmp_path) == tmp_path / "abc_fin.jpg"
    assert o.cmd[o.cmd.index("-ss") + 1] == "260.0" and "-t" not in o.cmd       # jusqu'au dernier instant


def _semaine(tmp_path, monkeypatch, lignes):
    monkeypatch.setattr(rapport_non_sures, "RACINE", tmp_path)
    d = tmp_path / "data" / "runs" / "2026-12-17"
    d.mkdir(parents=True, exist_ok=True)
    (d / "bot.json").write_text(json.dumps(lignes), "utf-8")
    return rapport_non_sures.controler_acquis("2026-12-17", ecrire=True)


def test_ligne_sure_perdue_est_une_regression(tmp_path, monkeypatch):
    sure = {"video_id": "a", "channel_id": "c", "confidence": "sur"}
    assert _semaine(tmp_path, monkeypatch, [sure]) == []
    r = _semaine(tmp_path, monkeypatch, [{**sure, "confidence": "a_verifier"}])
    assert [x["video_id"] for x in r] == ["a"]
    assert [x["video_id"] for x in _semaine(tmp_path, monkeypatch, [])] == ["a"]          # disparue : encore signalée


def test_meilleure_video_sure_du_meme_joueur_n_est_pas_une_regression(tmp_path, monkeypatch):
    _semaine(tmp_path, monkeypatch, [{"video_id": "a", "channel_id": "c", "confidence": "sur"}])
    assert _semaine(tmp_path, monkeypatch, [{"video_id": "b", "channel_id": "c", "confidence": "sur"}]) == []
