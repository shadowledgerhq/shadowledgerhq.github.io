"""Gabarit vidéo v4 (clips verticaux) : plans de 2 à 4 s, scène `liste` vertical seulement, mot-clé, cta ; l'horizontal ne change pas."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline" / "video"))
import rendu  # noqa: E402

EXEMPLE = RACINE / "videos" / "_exemples" / "bot" / "vertical_v4.json"
OUTILS = shutil.which("rsvg-convert") and shutil.which("ffmpeg") and Path(rendu.F_CJK.format("Bold")).exists()


@pytest.mark.parametrize("duree", [1, 3, 4, 4.5, 5, 8, 9, 10, 13, 21])
def test_plans_de_2_a_4_s(duree):
    c = rendu.decouper_plans(duree)
    assert c[0] == 0 and c[-1] == duree
    longueurs = [b - a for a, b in zip(c, c[1:])]
    assert all(l <= 4.0 + 1e-6 for l in longueurs)
    if duree >= 2:
        assert all(l >= 2.0 - 1e-6 for l in longueurs)


def test_plans_suivent_les_marqueurs():
    c = rendu.decouper_plans(21, [2.9, 5.2, 7.9, 12.0, 15.5, 19.4])
    longueurs = [b - a for a, b in zip(c, c[1:])]
    assert all(2 - 1e-6 <= l <= 4 + 1e-6 for l in longueurs)
    assert any(abs(x - 7.9) < 1e-6 for x in c) or any(abs(x - 5.2) < 1e-6 for x in c)


def test_exemple_a_une_scene_liste_vertical_seulement():
    v = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    liste = [s for s in v["scenes"] if s["type"] == "liste"]
    assert len(liste) == 1 and liste[0]["vertical_only"] is True
    assert "liste" in v["vertical"]["scenes"]
    assert 3 <= len(liste[0]["items"]) <= 5


@pytest.mark.skipif(not OUTILS, reason="rsvg-convert, ffmpeg ou police CJK absents")
def test_rendu_horizontal_ignore_liste_et_vertical_donne_des_plans():
    with tempfile.TemporaryDirectory() as tmp:
        h, v = Path(tmp) / "h", Path(tmp) / "v"
        for dossier, extra in ((h, []), (v, ["--vertical"])):
            subprocess.run([sys.executable, str(RACINE / "pipeline/video/rendu.py"), str(EXEMPLE), str(RACINE), "fr", str(Path(tmp) / "x.mp4"),
                            "--images", str(dossier)] + extra, check=True, cwd=RACINE)
        noms_h = sorted(p.name for p in h.glob("*.jpg"))
        assert not any("liste" in n for n in noms_h)                        # horizontal : scène liste ignorée
        noms_v = sorted(p.name for p in v.glob("*.jpg"))
        assert any(n.startswith("00-liste") for n in noms_v)
        assert any("plan1" in n for n in noms_v)                            # scènes > 4 s découpées


@pytest.mark.skipif(not OUTILS, reason="rsvg-convert, ffmpeg ou police CJK absents")
def test_zone_sure_images_verticales_et_plans():
    """Aucun pixel de contenu à droite de x = 940 (y de 130 à 1536), y compris sur les images …-planN.jpg (plans dézoomés)."""
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(RACINE / "pipeline/video/rendu.py"), str(RACINE / "videos/2026-11-26/bot/video.json"), str(RACINE), "fr",
                        str(Path(tmp) / "x.mp4"), "--images", tmp, "--vertical"], check=True, cwd=RACINE)
        images = sorted(Path(tmp).glob("*.jpg"))
        assert any("plan" in p.name for p in images)
        for p in images:
            im = Image.open(p).convert("RGB").crop((941, 130, 1080, 1536))
            assert max(max(px) for px in im.getdata()) <= 90, p.name
