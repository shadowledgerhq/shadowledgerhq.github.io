"""check_site_pw.py : fonctions pures (semaine récente, lignes classées, rapport) ; le contrôle complet exige Chromium (Action)."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_site_pw as c  # noqa: E402


def _depot(tmp):
    r = Path(tmp)
    (r / "data/runs/2026-12-03").mkdir(parents=True)
    (r / "data/runs/index.json").write_text(json.dumps({"weeks": [{"week": "2026-11-26", "boards": ["gb"]}, {"week": "2026-12-03", "boards": ["gb", "poc"]}]}), encoding="utf-8")
    rd = [{"element": "fire"}, {"element": "dark"}]
    rows = [{"player": "B", "confidence": "sur", "rank": 2, "runs_detail": rd}, {"player": "A", "confidence": "sur", "rank": 1, "runs_detail": rd}, {"player": "C", "confidence": "a_verifier", "rank": None}]
    (r / "data/runs/2026-12-03/gb.json").write_text(json.dumps(rows), encoding="utf-8")
    return r


def test_semaine_recente_et_lignes_classees():
    with tempfile.TemporaryDirectory() as tmp:
        r = _depot(tmp)
        assert c.semaine_recente(r)["week"] == "2026-12-03"
        assert [x["player"] for x in c.lignes_classees(r, "2026-12-03", "gb")] == ["A", "B"]
        assert c.lignes_classees(r, "2026-12-03", "poc") == []


def test_rapport_echec_et_ok():
    rap = c.Rapport()
    rap.ok("index.html", "x")
    rap.ko("build.html", "y")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "_controle.md"
        c.ecrire_rapport(rap, f, 360)
        t = f.read_text(encoding="utf-8")
        assert "**ÉCHEC**" in t and "build.html : y" in t


def test_repli_board_absent():
    assert c.repli_valide(["gb"], ["gb"], ["gb"])          # POC demandé, semaine GB seul : repli sur GB
    assert not c.repli_valide(["gb"], ["gb"], ["poc"])     # onglet actif absent de la semaine
    assert not c.repli_valide(["gb"], ["gb", "poc"], ["gb"])  # onglet en trop
    assert not c.repli_valide(["gb"], ["gb"], [])          # aucun onglet actif
