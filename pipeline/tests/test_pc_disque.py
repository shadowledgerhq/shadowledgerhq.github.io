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


def test_vieux_temp_purge_recent_garde(tmp_path):
    tmp = tmp_path / "t"; (tmp / "vieux").mkdir(parents=True); (tmp / "neuf").mkdir(); _vieux(tmp / "vieux", 24 * 8)
    (tmp / "sla_reparer_et_lancer.bat").write_text("x"); _vieux(tmp / "sla_reparer_et_lancer.bat", 24 * 30)
    pc_disque.nettoyer(tmp_path, tmp=tmp)
    assert not (tmp / "vieux").exists() and (tmp / "neuf").exists() and (tmp / "sla_reparer_et_lancer.bat").exists()


def test_renfort_allege_images_puis_git_add_fonctionne(tmp_path):
    import subprocess
    def git(*a):
        return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=tmp_path, check=True, capture_output=True, text=True).stdout
    git("init", "-q")
    (tmp_path / "docs" / "essais" / "ocr").mkdir(parents=True)
    (tmp_path / "docs" / "essais" / "ocr" / "a.jpg").write_text("a"); (tmp_path / "code.py").write_text("c")
    git("add", "-A"); git("commit", "-qm", "i")
    assert pc_disque.alleger(tmp_path)
    assert not (tmp_path / "docs" / "essais" / "ocr" / "a.jpg").exists() and (tmp_path / "code.py").exists()
    assert not pc_disque.alleger(tmp_path)                 # une seule fois
    neuf = tmp_path / "docs" / "essais" / "ocr" / "fin"
    neuf.mkdir(parents=True); (neuf / "b.jpg").write_text("b")
    git("add", "--sparse", "docs/essais/ocr/fin"); git("commit", "-qm", "b")
    assert "docs/essais/ocr/fin/b.jpg" in git("ls-files") and "docs/essais/ocr/a.jpg" in git("ls-files")
    assert git("status", "--porcelain") == ""


def test_place_juste_rogne_les_vieilles_videos_jusqu_au_seuil(tmp_path):
    v = tmp_path / ".cache_pc" / "videos" / "ab"; v.mkdir(parents=True)
    for nom, heures in (("a.mp4", 100), ("b.mp4", 60), ("c.mp4", 1)):
        (v / nom).write_bytes(b"x"); _vieux(v / nom, heures)
    libre = lambda p: 14 + (3 - len(list(v.iterdir())))             # chaque vidéo retirée rend 1 Go
    a = pc_disque.controler(tmp_path, None, tmp=tmp_path / "vide", libre=libre)
    assert sorted(f.name for f in v.iterdir()) == ["b.mp4", "c.mp4"] and "cache vidéos ancien : 1" in a[0] and "pipeline :" in a[0]
    pc_disque.controler(tmp_path, None, tmp=tmp_path / "vide", libre=lambda p: 10)
    assert [f.name for f in v.iterdir()] == ["c.mp4"]               # jamais les vidéos récentes
