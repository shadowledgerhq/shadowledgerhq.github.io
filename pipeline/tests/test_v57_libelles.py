"""06/12 (G800ZYLetno, dBlrS78-zmA, pc-boulot) : relecture d'une vidéo GB marquée « libellés inconnus » (`pc["libelles_inconnus"] = "ru"`)
-> « images : unsupported operand type(s) for -: 'int' and 'str' ». La marque de langue et la liste des instants gardés sont séparées."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc
import pc_lecture
from donnees import charger_config
from test_tri34 import OutilsImages, meta

CONFIG = charger_config()
SCORES = "12,345,678,901\n12,345,678,902\n12,345,678,903"      # écran de score sans libellé reconnu (libelles_inconnus.ressemble_score)


@pytest.fixture(autouse=True)
def _racine_temporaire(tmp_path, monkeypatch):
    monkeypatch.setattr(pc, "RACINE", tmp_path)
    monkeypatch.setattr(pc_lecture, "RACINE", tmp_path)


def _relire(etat, vid="dBlrS78-zmA"):
    video = {**meta(vid, ("gb",), "Guild Boss (F2P)601 Дней"), "duration": "PT4M29S", "lang": "ru"}
    o = OutilsImages({vid: {0: SCORES, 2: SCORES, 40: SCORES}})
    return pc.traiter_images(vid, video, o, CONFIG, [], etat, "2026-12-06")


@pytest.mark.parametrize("marque", ["ru", "es", "pt-BR"])
def test_relecture_d_une_video_marquee_libelles_inconnus(marque):
    etat = {"tri2": "fait", "libelles_inconnus": marque, "results_lus": [], "fin_dense": True, "tri3": "a_faire", "tri4": "a_faire"}
    _, avert, reporte = _relire(etat)
    assert avert is None or "unsupported operand" not in avert
    assert not reporte and etat["tri3"] == "fait"
    assert etat.get("libelles_inconnus") in (None, "ru")          # marque de langue reposée (ou retirée), jamais une liste
    assert "libelles_inconnus_t" not in etat


def test_ancienne_liste_d_instants_reprise():
    etat = {"libelles_inconnus": [0]}
    assert pc.instants_inconnus(etat) == [0] and "libelles_inconnus" not in etat
    etat = {"libelles_inconnus": "ko"}
    assert pc.instants_inconnus(etat) == [] and etat["libelles_inconnus"] == "ko"
