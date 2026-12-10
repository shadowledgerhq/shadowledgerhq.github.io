"""10/12 : archivage permanent des écrans Results GB (pc.archive_results) : seuls les écrans Results/record sont gardés."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pc_lecture  # noqa: E402


def test_archive_garde_seulement_results():
    with tempfile.TemporaryDirectory() as d:
        png = Path(d) / "x.png"
        png.write_bytes(b"x")
        out = Path(d) / "diag"
        pc_lecture.ARCHIVE_RESULTATS.add("VIDEO123456")
        try:
            pc_lecture._garder(out, "VIDEO123456", "tri4", 10, "texte sans écran reconnu", png)
            assert not out.exists() or not list(out.glob("*"))
            pc_lecture._garder(out, "AUTREVIDEO1", "tri4", 10, "texte sans écran reconnu", png)   # hors archive : comportement inchangé
            assert list(out.glob("AUTREVIDEO1_*"))
        finally:
            pc_lecture.ARCHIVE_RESULTATS.discard("VIDEO123456")


if __name__ == "__main__":
    test_archive_garde_seulement_results()
    print("ok")
