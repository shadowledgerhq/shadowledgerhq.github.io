"""v53 : cache local du PC (vidéos + OCR) — pipeline/pc_cache.py et Outils."""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pc  # noqa: E402
import pc_cache  # noqa: E402


def outils_avec_cache(tmp_path, appels):
    def executer(cmd, **kw):
        appels.append(cmd)
        if cmd[0] == "yt-dlp":
            sortie = [a for a in cmd if "%(ext)s" in a][0].replace("%(ext)s", "webm")
            Path(sortie).write_bytes(b"video")
        return subprocess.CompletedProcess(cmd, 0, stdout="Final Score 123", stderr="")
    cfg = {"yt_dlp": "yt-dlp", "images": {"format_video": "bv", "tesseract": "tesseract", "ocr_langues": "eng"}}
    o = pc.Outils(cfg, executer=executer)
    assert o.cache is None                      # jamais de cache avec des outils simulés
    o.cache = pc_cache.Cache({"dossier": str(tmp_path / "cache")}, tmp_path)
    return o


def test_video_telechargee_une_seule_fois(tmp_path):
    appels = []
    o = outils_avec_cache(tmp_path, appels)
    t1, t2 = tmp_path / "t1", tmp_path / "t2"
    t1.mkdir(), t2.mkdir()
    a = o.telecharger("abc", t1)
    b = o.telecharger("abc", t2)
    assert a == b and a.exists() and "cache" in str(a)
    assert sum(c[0] == "yt-dlp" for c in appels) == 1 and o.cache.stats["videos_reprises"] == 1


def test_ocr_repris_par_empreinte(tmp_path):
    appels = []
    o = outils_avec_cache(tmp_path, appels)
    p1, p2, p3 = tmp_path / "a.png", tmp_path / "b.png", tmp_path / "c.png"
    p1.write_bytes(b"img1"), p2.write_bytes(b"img1"), p3.write_bytes(b"img2")
    assert o.ocr(p1, "eng", 6) == o.ocr(p2, "eng", 6) == "Final Score 123"     # mêmes octets, autre fichier : repris
    o.ocr(p1, "eng", 7)                                                          # autres options : relu
    o.ocr(p3, "eng", 6)                                                          # autre image : relue
    assert sum(c[0] == "tesseract" for c in appels) == 3 and o.cache.stats["ocr_repris"] == 1


def test_purge(tmp_path):
    c = pc_cache.Cache({"dossier": str(tmp_path / "c"), "jours": 10, "videos_max_go": 1e-9}, tmp_path)
    vieux = c._dossier_videos("bv") / "x.webm"
    vieux.write_bytes(b"12345")
    os.utime(vieux, (time.time() - 20 * 86400,) * 2)
    assert c.purger() == 1 and not vieux.exists()


def test_desactive():
    assert pc_cache.ouvrir({"cache": {"actif": False}}, ".") is None
