"""Gabarit vidéo v5 (partie theorycraft) : cellules bilingues, secondes, barres dans la zone de contenu, nom du successeur (BOITE §8, 03/12)."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline" / "video"))
import rendu  # noqa: E402

VIDEO = RACINE / "videos" / "2026-11-26" / "bot" / "video.json"
OUTILS = shutil.which("rsvg-convert") and shutil.which("ffmpeg") and Path(rendu.F_CJK.format("Bold")).exists()


def test_cellule_bilingue():
    v = {"fr": "SJW en Poison bleu", "en": "SJW in Blue Poison"}
    assert rendu.formater(v, "texte", "fr") == "SJW en Poison bleu"
    assert rendu.formater(v, "texte", "en") == "SJW in Blue Poison"


def test_format_secondes():
    assert rendu.formater(19.5, "sec", "fr") == "19,5 s"
    assert rendu.formater(19.5, "sec", "en") == "19.5 s"
    assert rendu.formater(20, "sec", "fr") == "20 s"


def test_successeur_puissance_remanente():
    noms = rendu.charger_noms(str(RACINE))
    assert rendu.nom_db(noms, "successor", "rockpasa", "fr") == "Rockpasa"
    assert rendu.nom_db(noms, "successor", "rockpasa", "en") == "Rockpasa"      # EN vide -> nom FR
    assert rendu.nom_db(noms, "successor", "inconnu", "fr") == "inconnu"


def _scene(id_):
    import json
    v = json.loads(VIDEO.read_text(encoding="utf-8"))
    return v, next(s for s in v["scenes"] if s["id"] == id_)


@pytest.mark.parametrize("vertical", [False, True])
def test_barres_restent_dans_la_zone_de_contenu(vertical):
    np = pytest.importorskip("numpy")
    if not Path(rendu.F_INTER.format("Bold")).exists():
        pytest.skip("police Inter absente")
    v, sc = _scene("tc_buffs")
    ancien = rendu.VERT
    try:
        rendu.VERT = vertical
        rendu.W, rendu.H = (1080, 1920) if vertical else (1920, 1080)
        sc = dict(sc, narration=[])                       # sans sous-titres : seul le contenu est dessiné en bas
        a = np.asarray(rendu.s_barres(v, sc, "fr", 30.0, {}).convert("L"))
    finally:
        rendu.VERT = ancien
        rendu.W, rendu.H = (1080, 1920) if ancien else (1920, 1080)
    # vertical : rien entre le bas de la bande de contenu et la zone sûre du bas ; horizontal : rien entre le contenu et la ligne des sources
    zone = a[rendu.BAS_CONTENU_VERT:1536, :] if vertical else a[1080 - 205 - 20:1080 - 205 - 2, :]
    assert int((zone > 90).sum()) == 0


@pytest.mark.skipif(not OUTILS, reason="rsvg-convert, ffmpeg ou polices absents")
def test_images_tc_zone_sure_verticale():
    np = pytest.importorskip("numpy")
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(RACINE / "pipeline" / "video" / "rendu.py"), str(VIDEO), str(RACINE), "fr",
                        str(Path(tmp) / "x.mp4"), "--vertical", "--images", tmp], check=True, capture_output=True)
        imgs = sorted(Path(tmp).glob("*tc_*.jpg"))
        assert imgs
        for f in imgs:
            a = np.asarray(Image.open(f).convert("L"))
            assert int((a[130:1536, 940:] > 90).sum()) == 0, f.name


def test_team_vertical_au_dessus_du_mot_cle():
    np = pytest.importorskip("numpy")
    if not Path(rendu.F_INTER.format("Bold")).exists():
        pytest.skip("police Inter absente")
    v, sc = _scene("tc_team")
    ancien = rendu.VERT
    try:
        rendu.VERT, (rendu.W, rendu.H) = True, (1080, 1920)
        a = np.asarray(rendu.s_team(v, dict(sc, narration=[]), "fr", 60.0, {"db": rendu.charger_noms(str(RACINE))}).convert("L"))
    finally:
        rendu.VERT = ancien
        rendu.W, rendu.H = (1080, 1920) if ancien else (1920, 1080)
    assert int((a[rendu.BAS_CONTENU_VERT:1536] > 90).sum()) == 0
