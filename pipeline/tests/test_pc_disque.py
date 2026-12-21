import os
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
import pc_disque


def _vieux(p, heures):
    t = time.time() - heures * 3600
    os.utime(p, (t, t))


def test_orphelins_tmp_supprimes_seulement_si_vieux(tmp_path):
    tmp = tmp_path / "t"; tmp.mkdir()
    vieux, recent, autre = tmp / "tmpab12cd34", tmp / "tmpzz99yy88", tmp / "monprogramme"
    for d in (vieux, recent, autre):
        d.mkdir(); (d / "v.mp4").write_bytes(b"x" * 1000)
    _vieux(vieux, 30); _vieux(autre, 99)
    r = pc_disque.nettoyer(tmp_path, tmp=tmp)
    assert not vieux.exists() and recent.exists() and autre.exists() and r["liberes_go"] > 0


def test_pc_log_reduit_et_vieux_ocr_purges(tmp_path):
    logs = tmp_path / "logs"; (logs / "ocr").mkdir(parents=True)
    (logs / "pc.log").write_bytes(b"a" * 3_000_000)
    vieux, neuf = logs / "ocr" / "a.png", logs / "ocr" / "b.png"
    vieux.write_bytes(b"1"); neuf.write_bytes(b"2"); _vieux(vieux, 24 * 5)
    pc_disque.nettoyer(tmp_path, {"pc_log_max_mo": 1}, tmp=tmp_path / "vide")
    assert (logs / "pc.log").stat().st_size == 1_000_000 and not vieux.exists() and neuf.exists()


def test_urgence_vide_le_cache_video(tmp_path):
    v = tmp_path / ".cache_pc" / "videos" / "ab"; v.mkdir(parents=True)
    (v / "x.mp4").write_bytes(b"x")
    pc_disque.nettoyer(tmp_path, tmp=tmp_path / "vide")
    assert (v / "x.mp4").exists()
    pc_disque.nettoyer(tmp_path, tmp=tmp_path / "vide", urgence=True)
    assert not (v / "x.mp4").exists()


def test_assez_de_place_aucune_alerte(tmp_path):
    assert pc_disque.controler(tmp_path, None, libre=lambda p: 100) == []


def test_place_juste_alerte_apres_purge(tmp_path):
    tmp = tmp_path / "t"; (tmp / "tmpab12cd34").mkdir(parents=True); _vieux(tmp / "tmpab12cd34", 30)
    etats = iter([10, 12])
    a = pc_disque.controler(tmp_path, None, tmp=tmp, libre=lambda p: next(etats))
    assert len(a) == 1 and "12.0 Go libres" in a[0] and "temp orphelins" in a[0]


def test_disque_plein_arret_propre_avec_detail(tmp_path):
    (tmp_path / "logs").mkdir(); (tmp_path / "logs" / "x").write_bytes(b"x" * 10)
    with pytest.raises(pc_disque.DisquePlein) as e:
        pc_disque.controler(tmp_path, None, tmp=tmp_path / "vide", libre=lambda p: 1.0)
    assert "1.0 Go libres" in str(e.value) and "plus gros" in str(e.value) and isinstance(e.value, OSError)


def test_desactive(tmp_path):
    assert pc_disque.controler(tmp_path, {"disque": {"actif": False}}, libre=lambda p: 0) == []
