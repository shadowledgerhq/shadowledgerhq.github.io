"""22/12 : non-régression des échecs de lecture TRANSFORMÉS en succès. Chaque cas = une image réelle archivée (docs/essais/ocr) dont les valeurs ont
été vérifiées À L'ŒIL (valeurs écrites ici). Pour ajouter un cas : image + valeurs vues à l'écran dans CAS_BOT ; un échec = la lecture a régressé.
Gabarits seulement (OpenCV, sans tesseract) : tourne partout."""
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline"))
cv2 = pytest.importorskip("cv2")
import chrono_gabarits
import ocr_ecrans
from donnees import charger_config

CONFIG = charger_config()
OCR = RACINE / "docs/essais/ocr"

# (image, phases lues à l'écran, temps de jeu affiché, pourquoi c'était un échec)
CAS_BOT = [
    ("E3zOkiBGZxs_recherche_43_bot.jpg", ["00:03.646", "00:06.958", "00:13.491"], "00:13", "client japonais : temps de jeu non lu (21/12)"),
    ("XA92VSDkb7w_tri3_270_bot.jpg", ["00:04.117", "00:07.793", "00:15.101"], "00:15", "capture VLC avec bandes et fenêtre : phases illisibles (22/12)"),
    ("4-wVIHALUc0_recherche_343_bot.jpg", ["00:03.197", "00:07.314", "00:13.916"], "00:14", "client coréen : Play Time 14 pour 13.916 (22/12)"),
]


@pytest.mark.parametrize("nom,phases,temps_jeu,_pourquoi", CAS_BOT, ids=[c[0][:11] for c in CAS_BOT])
def test_bot_image_reelle_lue_par_gabarits(nom, phases, temps_jeu, _pourquoi):
    f = OCR / nom
    if not f.exists():
        pytest.skip("image archivée absente")
    lu = chrono_gabarits.lire_image(f, CONFIG)
    assert lu, "écran non trouvé par les gabarits"
    assert [v[0] for v in lu["phases"]] == phases
    assert lu["temps_jeu"][0] == temps_jeu


def _lec(t, confiance, notes, score=15.101, v27=False):
    return {"video_id": "v", "mode": "bot", "score": score, "score_source": "video-complete", "t": t, "damage": None, "team": None,
            "exact": confiance == "sur", "confidence": confiance, "notes": list(notes), "detail": {"phases": [4.117, 7.793, score]}}


def test_lecture_sure_plus_tardive_ne_est_pas_ecrasee_par_une_non_sure_plus_ancienne():
    """XA92VSDkb7w : même score lu à t=229 sans zone (`a_verifier`) puis à t=231 confirmé : la lecture `sûr` est gardée."""
    ancienne = _lec(229, "a_verifier", ["contrôle BOT : écran BOT illisible (phases, chrono ou Play Time)"])
    sure = _lec(231, "sur", [])
    sortie = ocr_ecrans.dedoublonner_lectures([ancienne, sure])
    assert [(l["t"], l["confidence"]) for l in sortie] == [(231, "sur")]


def test_deux_lectures_non_sures_gardent_la_plus_ancienne():
    a, b = _lec(229, "a_verifier", ["x"]), _lec(231, "a_verifier", ["x"])
    assert [l["t"] for l in ocr_ecrans.dedoublonner_lectures([b, a])] == [229]


def test_la_barre_sur_n_est_pas_assouplie_par_le_remplacement():
    """Le remplacement ne rend jamais `sûr` une lecture qui ne l'est pas : seule une lecture déjà `sûr` peut remplacer."""
    sortie = ocr_ecrans.dedoublonner_lectures([_lec(229, "a_verifier", ["x"]), _lec(231, "a_verifier", ["y"])])
    assert all(l["confidence"] != "sur" for l in sortie)


# POC : écran de palier réel, valeurs lues à l'œil (22/12 : tesseract lisait Rank Score 17 261 076 et une contribution fausse -> 3 POC sur 3 non sûres)
# IgudiMPVIKc : pourcentages d'équipe (zone trop haute) ; en_FV2u_AyE : titre « Ter 19 », total à 14 chiffres coupé, contributions tronquées mais somme juste
CAS_POC = [("9JjZfUx-WCI_palier_158_poc_palier.jpg", 18, 1, 17261078, 13738365637344),
           ("IgudiMPVIKc_tri3_183_poc_palier.jpg", 5, 1, 4362165, 2714813504),
           ("en_FV2u_AyE_tri3_141_poc_palier.jpg", 19, 2, 18863797, 68246103954639)]


@pytest.mark.parametrize("nom,tier,equipe,rank,total", CAS_POC, ids=[c[0][:11] for c in CAS_POC])
def test_poc_palier_image_reelle(nom, tier, equipe, rank, total):
    import shutil
    import tempfile
    import pc
    import poc_palier
    f = OCR / nom
    if not f.exists() or not shutil.which("tesseract"):
        pytest.skip("image archivée ou tesseract absent")
    outils = pc.Outils(CONFIG["pc"])
    outils.cache = None
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "a.png"
        cv2.imwrite(str(png), cv2.imread(str(f)))
        e = poc_palier.lire(outils, png, f.with_suffix(".txt").read_text("utf-8"))
    assert (e["tier"], e["team"], e["rank_score"], e["total_contribution"]) == (tier, equipe, rank, total)
    assert poc_palier.controles(e)[0]
    if nom.startswith("IgudiMPVIKc"):
        assert e["team_pct"] == [36.21, 0.0] and e["player"] == 544005380
    if nom.startswith("en_FV2u"):
        assert e["player"] == 1523497798940 and e["hunters"][0] == 65538169806466


def test_play_time_arrondi_ou_tronque_accepte_mais_pas_autre_chose():
    """22/12, accord d'Alexis : 13.916 avec Play Time 14 (4-wVIHALUc0) est valide ; 13.916 avec 15 ou 12 ne l'est pas."""
    import ecrans
    assert ecrans.controle_bot_zones([3.197, 7.314, 13.916], 14)[0]
    assert ecrans.controle_bot_zones([3.197, 7.314, 13.916], 13)[0]
    assert not ecrans.controle_bot_zones([3.197, 7.314, 13.916], 15)[0]
    assert not ecrans.controle_bot_zones([3.197, 7.314, 13.916], 12)[0]


def test_bot_ligne_doree_en_haut_le_bandeau_est_celui_du_joueur():
    """23/12 (9Kdg4w54C1s) : le cadre doré est sur la 1re des 2 lignes du classement (t=53) : le bandeau lu doit être 00:16.558 (le joueur), pas 16.679
    (l'autre ligne) ; phase 3 turquoise lue par au moins 2 vues. Sur l'image où la ligne dorée est en bas (t=50), le bandeau reste lu en bas."""
    haut, bas = OCR / "9Kdg4w54C1s_tri3_53_bot.jpg", OCR / "9Kdg4w54C1s_recherche_50_bot.jpg"
    if not haut.exists() or not bas.exists():
        pytest.skip("image archivée absente")
    lu = chrono_gabarits.lire_image(haut, CONFIG)
    assert "00:16.558" in lu["bandeau"] and "00:16.679" not in lu["bandeau"]
    assert sum(1 for v in lu["phases"][2] if v == "00:16.558") >= 2
    assert "00:16.558" in chrono_gabarits.lire_image(bas, CONFIG)["bandeau"]


def test_bot_ecran_ipad_4_3_japonais_lu():
    """23/12 (SJGCu1iH6W8) : écran RESULT en 4:3 jamais reconnu (capture d'Alexis) ; il doit l'être, seul et encadré de bandes noires latérales."""
    import tempfile
    im = cv2.imread(str(Path(__file__).parent / "fixtures" / "bot_result_ipad_ja_SJGC.png"))
    s = cv2.resize(im, None, fx=1080 / im.shape[0], fy=1080 / im.shape[0], interpolation=cv2.INTER_CUBIC)
    cadre = cv2.copyMakeBorder(s, 0, 0, (1920 - s.shape[1]) // 2, 1920 - s.shape[1] - (1920 - s.shape[1]) // 2, cv2.BORDER_CONSTANT, value=0)
    with tempfile.TemporaryDirectory() as tmp:
        for image in (im, cadre):
            f = Path(tmp) / "a.png"
            cv2.imwrite(str(f), image)
            lu = chrono_gabarits.lire_image(f, CONFIG)
            assert lu and [v[0] for v in lu["phases"]] == ["00:03.732", "00:07.390", "00:13.786"]
            assert lu["bandeau"][0] == "00:13.786" and lu["temps_jeu"][0] == "00:13"
