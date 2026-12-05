"""Recalcul du classement après une poussée de lectures d'un PC de renfort (05/12)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from classement_lectures import semaines_touchees

RACINE = Path(__file__).resolve().parents[2]


def test_semaine_du_fichier_de_lectures():
    f = ["data/runs/2026-12-03/_lectures.json", "data/processed.json", "data/runs/2026-12-03/_lectures.json"]
    assert semaines_touchees(f, "2026-12-10") == ["2026-12-03"]


def test_processed_seul_semaine_en_cours():
    assert semaines_touchees(["data/processed.json"], "2026-12-03") == ["2026-12-03"]


def test_autres_fichiers_ignores():
    assert semaines_touchees(["data/pcs/pc-boulot.json", "data/runs/2026-12-03/gb.json"], "2026-12-03") == []


def test_workflow_declenche_par_les_lectures():
    wf = (RACINE / ".github/workflows/classement-lectures.yml").read_text(encoding="utf-8")
    assert "data/runs/**/_lectures.json" in wf and "data/processed.json" in wf
    assert "classement_lectures.py" in wf and "pousser_github.py" in wf
    assert "group: etape1-donnees" not in wf     # ne doit pas annuler un passage quotidien en attente
