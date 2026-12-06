"""06/12 : chapitres de la description (Alexis) -> écran Results cherché avant chaque changement de chapitre."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scores  # noqa: E402
from pc_lecture import departs_chapitres  # noqa: E402

WILLIAN = """#sololeveling #guildboss

0:00 Start
0:12 Dark Run
3:57 Dark Set
4:56 Fire Weapon Guide
5:16 Fire Run
8:53 Fire Set

This video is a quick summary of my 97.2T Dark Team run"""


def test_chapitres_willian():
    ch = scores.chapitres(WILLIAN)
    assert [c[0] for c in ch] == [0, 12, 237, 296, 316, 533]
    assert ch[1][1] == "Dark Run" and ch[-1][1] == "Fire Set"


def test_pas_de_chapitres():
    assert scores.chapitres("205 RC 97.2T") == []
    assert scores.chapitres("0:12 Dark Run\n3:57 Dark Set") == []          # ne commence pas à 0:00 (règle YouTube)
    assert scores.chapitres("0:00 a\n3:57 b\n1:00 c") == []                # non croissants
    assert scores.chapitres("- 0:00 intro\n- 1:02:03 fin") == [[0, "intro"], [3723, "fin"]]


def test_departs_avant_chaque_chapitre():
    meta = {"mode_guess": ["gb"], "chapitres": scores.chapitres(WILLIAN)}
    assert departs_chapitres(meta, [], 588, {}) == [(207, True), (266, True), (286, True), (503, True)]
    # Results déjà lu vers 3:50 : pas de départ pour 3:57 ; chapitre au-delà de la durée ignoré
    assert (207, True) not in departs_chapitres(meta, [230], 588, {})
    assert departs_chapitres(meta, [], 300, {}) == [(207, True), (266, True)]
    assert departs_chapitres({**meta, "mode_guess": ["poc"]}, [], 588, {}) == []
    assert departs_chapitres(meta, [], 588, {"gb": {"chapitres_actif": False}}) == []
    assert departs_chapitres({"mode_guess": ["gb"]}, [], 588, {}) == []
