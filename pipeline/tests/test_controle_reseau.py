import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controle_reseau
import etat_pc
from test_etat_pc import _ts, _vus


def _lancer(page):
    tmp = Path(tempfile.mkdtemp())
    (tmp / "docs").mkdir()
    (tmp / "docs" / "etat_pc.md").write_text(page, encoding="utf-8")
    (tmp / "data" / "runs" / "2026-12-03").mkdir(parents=True)
    controle_reseau.R = tmp
    sortie = io.StringIO()
    with redirect_stdout(sortie):
        controle_reseau.main()
    return sortie.getvalue()


def test_pc_muet_alerte_avec_commande():
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    page = etat_pc.construire(_ts(5, 17, 5), _vus(perso=_ts(5, 8), lycee=_ts(5, 17), boulot=_ts(5, 16)), {})
    sortie = _lancer(page)
    assert "ALERTE: pc-perso MUET" in sortie and "A_FAIRE: pc-perso" in sortie and "0_demarrer.bat" in sortie
    assert "UTC" not in sortie


def test_page_saine_pas_d_alerte_muet():
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    page = etat_pc.construire(_ts(5, 15, 23), _vus(perso=_ts(5, 8), lycee=_ts(5, 15, 23), boulot=_ts(5, 14)), {})
    assert "MUET" not in _lancer(page)
