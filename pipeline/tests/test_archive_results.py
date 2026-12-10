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


def test_hud_elements_suffisants():
    import pc
    def hud(t, els):
        return {"video_id": "V", "t": t, "detail": {"ecran": "combat", "elements_hud": els, "elements_hud_par_t": {str(t): els}}}
    assert not pc.hud_elements_suffisants([hud(213, ["fire"] * 3)], "V", 217)            # SNG : une seule image
    assert not pc.hud_elements_suffisants([], "V", 562)                                    # Debom : aucune
    assert pc.hud_elements_suffisants([hud(200, ["fire"] * 3), hud(213, ["fire", None, "fire"])], "V", 217)
    assert not pc.hud_elements_suffisants([hud(100, ["fire"] * 3), hud(213, ["fire"] * 3)], "V", 217)   # trop ancien (> 30 s)



if __name__ == "__main__":
    test_archive_garde_seulement_results()
    test_hud_elements_suffisants()
    print("ok")

