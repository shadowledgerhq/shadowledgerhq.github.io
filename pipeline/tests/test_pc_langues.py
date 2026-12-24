import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc_langues

CFG = {"ocr_langues": "eng+kor+jpn", "ocr_langues_video": {"ru": "rus"}}


def test_langues_manquantes_installees(tmp_path):
    exe = tmp_path / "T" / "tesseract.exe"; (exe.parent / "tessdata").mkdir(parents=True); exe.write_text("")
    (exe.parent / "tessdata" / "eng.traineddata").write_text("e")
    d, urls = tmp_path / "d", []
    def faux(url, dest):
        urls.append(url); Path(dest).write_text("x")
    a = pc_langues.assurer(CFG, str(exe), dossier=d, telecharger=faux)
    assert sorted(p.name for p in d.iterdir()) == [f"{l}.traineddata" for l in ("eng", "jpn", "kor", "rus")]
    assert len(urls) == 3 and "rus" in a[0]
    assert pc_langues.assurer(CFG, str(exe), dossier=d, telecharger=faux) == []


def test_reseau_coupe_signale(tmp_path):
    exe = tmp_path / "tesseract.exe"; exe.write_text("")
    def panne(url, dest):
        raise OSError("réseau")
    a = pc_langues.assurer(CFG, str(exe), dossier=tmp_path / "d", telecharger=panne)
    assert "impossibles" in a[-1] and not (tmp_path / "d" / "rus.traineddata").exists()
