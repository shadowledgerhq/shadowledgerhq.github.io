"""24/12 (jPHESmPiuXQ, El Monarca) : colonne de gauche à bandes noires et balayage de fenêtres après un 1er écran Results."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bandes_noires  # noqa: E402
import pc_lecture  # noqa: E402


def test_colonne_gauche_elargie_a_droite():
    cadre = (0.0, 0.0944, 1.0, 0.8056)
    zone = [0.145, 0.382, 0.115, 0.045]
    rang, autre = (bandes_noires.recaler(zone, cadre, n) for n in ("rang_1", "boss"))
    assert rang[0] == autre[0] and round(rang[2] - autre[2], 4) == bandes_noires.MARGE_DROITE


def test_balayage_fenetres_continue_apres_un_results(monkeypatch):
    appels = []

    def faux(vid, meta, outils, config, chemin, tmp, fin, langs, journal, ocr_debug, source, pas, debut_s=0):
        appels.append(debut_s)
        t = next((x for x in (500, 700) if debut_s <= x < fin), None)
        return ([{"t": t, "detail": {"t_fin": t + 5}}], 1, t) if t else ([], 1, None)

    monkeypatch.setattr(pc_lecture, "balayer_results", faux)
    lectures, _ = pc_lecture.balayer_fenetres("v", {}, None, {}, "c", "t", [[405, 864]], 874, "", print, None, "video-complete", 3)
    assert [l["t"] for l in lectures] == [500, 700] and appels == [405, 508, 708]


def _lec(rc, final, joueur):
    return {"detail": {"par_t": [[1, {"rage_count": rc, "final_score": final, "player_score": joueur}]], "votes": {
        "rage_count": [[rc, 1]], "final_score": [[final, 1]], "player_score": [[joueur, 1]]}},
        "score": rc, "damage": final}


def test_deux_results_montes_bout_a_bout_separes():
    import ocr_ecrans
    a, b = _lec(174, 19503082503363, 7505361685235), _lec(177, 24037409085611, 5730979001635)
    assert ocr_ecrans._autre_resultat([a], b)
    # compteur qui monte : même Player's Score, valeurs pas stables
    assert not ocr_ecrans._autre_resultat([a], _lec(177, 24037409085611, 7505361685235))
