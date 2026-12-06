"""06/12 : lecteur de chiffres du Results GB par gabarits (`chiffres_gb`) et choix du Final Score par la somme exacte."""
import json
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chiffres_gb as C  # noqa: E402
import ecrans  # noqa: E402
import ocr_ecrans  # noqa: E402
from donnees import charger_config  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
OCR = RACINE / "docs" / "essais" / "ocr"
cv2 = pytest.importorskip("cv2")


def _sans(video):
    """Gabarits appris SANS les images de `video` (on ne teste jamais sur ce qui a servi à apprendre)."""
    ex = json.loads((C.DOSSIER / "exemples.json").read_text("utf-8"))["exemples"]
    d = tempfile.mkdtemp()
    j = Path(d) / "e.json"
    j.write_text(json.dumps({"exemples": [e for e in ex if video not in e["image"]]}), "utf-8")
    C.apprendre(j, dossier=d)
    return C.gabarits(d)


def _run(video, motif="*results*.jpg", successeur=True):
    config = charger_config()
    tpl = _sans(video)
    return C.reunir([C.candidats_image(f, config, successeur, tpl=tpl) for f in sorted(OCR.glob(f"{video}{motif}"))])


def _resoudre(cand):
    sucs = cand.get("successor_score")
    return ecrans.final_par_candidats({c: cand.get(c, []) for c in ecrans.CHAMPS_SOMME}, sucs)


def test_ahmad_somme_exacte_avec_successor_et_rang1_dore():
    """qXP0zbsJjxw : tesseract lisait Hunter Rank 1 « 92… » (5 doré lu 9) et perdait le « 11, » du Successor Score."""
    res = _resoudre(_run("qXP0zbsJjxw"))
    assert res and res[0]["final_score"] == 96364870583862
    assert res[0]["hunter_rank_1"] == 52129459026047 and res[0]["successor_score"] == 11772115926085


def test_eden_run2_somme_exacte():
    res = _resoudre(_run("qQnBHDN5Rts", "*_23[12]_gb_results*.jpg"))
    assert res and res[0]["final_score"] == 16123960962213


def test_zefir_somme_exacte_avec_tesseract():
    """dBlrS78-zmA : le rang 4 (portrait qui déborde) n'est lu entier que par tesseract : la réunion des candidats ferme la somme."""
    cand = _run("dBlrS78-zmA")
    cand["hunter_rank_4"] = sorted(set(cand.get("hunter_rank_4", [])) | {247991661604})      # vote tesseract (7 images, _lectures.json)
    res = _resoudre(cand)
    assert res and res[0]["final_score"] == 11594437356343


def test_sans_successor_releve_alexis():
    """pqw3q_sOO9U (RaidenShadow run 1) : même Final Score que le relevé d'Alexis."""
    res = _resoudre(_run("pqw3q_sOO9U", successeur=False))
    assert res and res[0]["final_score"] == 18045346236195


def test_final_par_candidats_ambigu_ou_faux():
    base = {"player_score": [10], "hunter_rank_1": [5], "hunter_rank_2": [4], "hunter_rank_3": [3], "hunter_rank_4": [2],
            "hunter_rank_5": [1], "hunter_rank_6": [1], "final_score": [26]}
    assert ecrans.final_par_candidats(base)[0]["final_score"] == 26
    assert ecrans.final_par_candidats({**base, "final_score": [27]}) is None                      # aucune somme exacte
    assert ecrans.final_par_candidats({**base, "player_score": [10, 11], "final_score": [26, 27]}) is None   # deux Final Score possibles
    assert ecrans.final_par_candidats({**base, "final_score": [30]}, [4])[0]["successor_score"] == 4
    assert ecrans.final_par_candidats({**base, "hunter_rank_6": []}) is None                       # champ non lu : rien


def test_fusion_prend_les_gabarits():
    """La fusion d'une run retient le Final Score de la somme exacte obtenue avec les candidats des gabarits."""
    votes = {"player_score": {28045467258009: 2}, "hunter_rank_1": {92129459026047: 3}, "hunter_rank_2": {1648364933990: 3},
             "hunter_rank_3": {1120224853032: 3}, "hunter_rank_4": {633703555961: 3}, "hunter_rank_5": {587810043127: 3},
             "hunter_rank_6": {427724987611: 3}, "final_score": {96364870583862: 3}}
    gab = {"hunter_rank_1": [52129459026047, 2129459026047], "successor_score": [11772115926085]}
    choix, note = ocr_ecrans.resoudre_par_gabarits(votes, gab, {"successeur_present": True, "successor_score": 772115926085})
    assert choix["final_score"] == 96364870583862 and choix["successor_score"] == 11772115926085
    assert note.startswith("somme exacte par gabarits")
    assert ocr_ecrans.resoudre_par_gabarits(votes, {}, {}) is None


def test_sans_opencv_ou_sans_gabarits_rien():
    assert C.lire_nombre(None) == []
    assert C.lire_nombre(cv2.imread(str(next(OCR.glob("qXP0zbsJjxw*_236_gb_results.jpg")))), tpl={}) == []


def test_results_coreen_mal_lu_reconnu():
    """WERAD lGiP2VegAQo t=228 : image entière mal lue (seuls « 플레이어 스코어 », « 계승자 스코어 », « 다시하기 », « 나가기 ») = Results GB ;
    les gabarits lisent le Final Score relevé par Alexis."""
    config = charger_config()
    texte = (OCR / "lGiP2VegAQo_balayage_228.txt").read_text("utf-8")
    assert ocr_ecrans.detecter(texte, config) == "gb_results_partiel"
    assert ocr_ecrans.detecter("이번 기록 플레이어 스코어 다시하기 나가기", config) != "gb_results_partiel"
    cand = C.candidats_image(OCR / "lGiP2VegAQo_balayage_228.jpg", config, True, tpl=_sans("lGiP2VegAQo"))
    assert 102880097751894 in cand.get("final_score", [])       # la somme exacte se ferme à la fusion avec les lectures tesseract
