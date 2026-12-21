"""21/12 : Results GB filmé sur téléphone (image plus large que 16:9), somme exacte, HUD regroupé, zones BOT, sur les images archivées réelles."""
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline"))
pytest.importorskip("cv2")

import chiffres_gb  # noqa: E402
import ecrans  # noqa: E402
import elements_recommandes  # noqa: E402
import format_large  # noqa: E402
import ocr_ecrans  # noqa: E402
import pc_lecture  # noqa: E402
from donnees import charger_config  # noqa: E402

CONFIG = charger_config()
OCR = RACINE / "docs" / "essais" / "ocr"


def _zones():
    g = CONFIG["gb"]
    std = {k: v for k, v in g["zones"].items() if isinstance(v, list)}
    return std, {**std, **{k: v for k, v in g["zones_successeur"].items() if isinstance(v, list)}}


@pytest.mark.parametrize("nom, layout, final, rc", [
    ("ICBktZM68iQ_recherche_214_gb_results", "successeur", 107209050962419, 204),       # 1280x656, sans encoche ; libellé Successor perdu par l'OCR
    ("5AIEdmBHDeQ_recherche_223_gb_results", "successeur", 136031452999996, 209),       # 1920x878, encoche
    ("H_O3mCDrBYI_recherche_261_gb_results", "standard", 1417557469327, 126),           # 2408x1080, encoche, pas de Successor
])
def test_lecture_format_large(nom, layout, final, rc):
    f = OCR / f"{nom}.jpg"
    if not f.exists():
        pytest.skip("image archivée absente")
    lay, zones = format_large.zones_larges(f, *_zones())
    c = chiffres_gb.candidats_image(f, CONFIG, zones=zones)
    assert lay == layout and c["final_score"] == [final]
    assert chiffres_gb.candidat_rage_count(f, CONFIG, zones=zones) == rc
    if nom.startswith("ICB"):
        choix, _ = ecrans.final_par_candidats({k: c[k] for k in ecrans.CHAMPS_SOMME}, c["successor_score"])
        assert choix["final_score"] == final


def test_est_large():
    assert format_large.est_large(1920, 878) and format_large.est_large(1280, 656)
    assert not format_large.est_large(1920, 1080) and not format_large.est_large(608, 1080) and not format_large.est_large(3000, 1000)


def test_final_par_candidats_nombreux_candidats():
    """10 candidats par ligne (10^7 combinaisons) : trouvé en deux moitiés ; deux Final Score possibles : rien."""
    bruit = [10 ** 6 + 7 * k * k for k in range(9)]
    vrais = [500, 400, 300, 200, 100, 50, 25]
    cand = {c: [v] + bruit for c, v in zip(ecrans.CHAMPS_SOMME, vrais)}
    cand["final_score"] = [sum(vrais)]
    assert ecrans.final_par_candidats(cand)[0]["final_score"] == sum(vrais)
    cand["final_score"] = [sum(vrais), sum(vrais) - 500 + bruit[0]]
    assert ecrans.final_par_candidats(cand) is None


def test_successeur_zero_prouve_par_la_somme():
    v = {"player_score": 5000, **{f"hunter_rank_{k}": 1000 * k for k in range(1, 7)}, "final_score": 26000}
    choix, _ = ocr_ecrans.resoudre_par_gabarits({}, {k: [x] for k, x in v.items()}, {"successeur_present": True, "successor_score": None})
    assert choix["successor_score"] == 0


def test_bot_play_time_sans_bandeau_demande_les_zones():
    texte = "Results\nBaruka\nPlay Time 00:15\nPhase1 00:04.117\nPhase2 00:07.793\nPhase3 00:15.101"
    assert not pc_lecture._bot_texte_complet(texte, CONFIG)
    assert pc_lecture._bot_texte_complet(texte + "\n00:15.101", CONFIG)


def test_hud_regroupe_ne_coupe_pas_un_results():
    base = {"video_id": "V", "mode": "gb", "notes": [], "exact": False, "confidence": "a_verifier", "stage": None, "team": None}
    hud = {**base, "t": 520, "score": None, "score_source": None, "damage": None,
           "detail": {"ecran": "combat", "hud_points": None, "chrono_hud": 5, "hud_rage_count": 150, "t_debut": 170, "t_fin": 520,
                      "elements_hud_par_t": {"170": [None] * 3, "240": [None] * 3, "340": [None] * 3}}}
    res = [{**base, "t": t, "score": 181, "score_source": "debut-fin", "damage": 29673525016562,
            "detail": {"player_score": 1, "hunter_ranks": [None] * 6, "play_time": "03:00", "successeur_present": False}} for t in (259, 260, 261)]
    sortie = [l for l in ocr_ecrans.fusionner_results([hud] + res, CONFIG) if l["score"] is not None]
    assert len(sortie) == 1 and sortie[0]["detail"]["n_images"] == 3


def test_element_recommande_lumiere():
    f = OCR / "Ou21XyvuOL8_recherche_484_gb_record.jpg"
    if not f.exists():
        pytest.skip("image archivée absente")
    assert elements_recommandes.lire(f) == ["dark", "light"]
