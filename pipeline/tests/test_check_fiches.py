"""Garde-fous de l'erreur Ahmad1195 du 05/12/2026 (qXP0zbsJjxw) : couleur Ténèbres lue « water », puis « autre semaine »."""
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
RACINE = ICI.parent.parent

import check_fiches  # noqa: E402
import elements_hud  # noqa: E402

CFG = json.loads((RACINE / "pipeline/config/etape1.json").read_text(encoding="utf-8"))["elements_hud"]
VIDEOS = {"qXP0zbsJjxw": "2026-12-03T06:38:59Z", "Ahmad1195": "2026-12-03T06:38:59Z", "vieille": "2026-12-02T23:30:00Z"}


def test_reset_jeudi_01h_paris():
    assert check_fiches.reset_de_la_semaine("2026-12-03").isoformat() == "2026-12-03T00:00:00+00:00"
    assert check_fiches.publiee_apres_reset("2026-12-03T06:38:59Z", "2026-12-03")
    assert not check_fiches.publiee_apres_reset("2026-12-02T23:30:00Z", "2026-12-03")


def test_autre_semaine_refusee_sans_preuve():
    ligne = "| Ahmad1195 | 205 | à vérifier : la run peut dater du 26/11 (Feu + Eau) |"
    assert check_fiches.controler_texte(ligne, "2026-12-03", VIDEOS)
    assert not check_fiches.controler_texte(ligne + " preuve : boss du 26/11 lu sur le Results", "2026-12-03", VIDEOS)
    assert not check_fiches.controler_texte("vieille : semaine précédente ?", "2026-12-03", VIDEOS)   # publiée avant le reset


def test_element_d_image_doit_etre_suppose():
    assert check_fiches.controler_texte("Ahmad1195 : équipe Eau au HUD (à vérifier)", "2026-12-03", {})
    assert not check_fiches.controler_texte("Ahmad1195 : HUD violet, supposé Ténèbres", "2026-12-03", {})


def test_violet_tenebres_n_est_plus_lu_eau():
    for f in ("qXP0zbsJjxw_tri4_20_gb_combat.jpg", "qXP0zbsJjxw_recherche_228_gb_combat.jpg"):
        assert elements_hud.lire_losanges(RACINE / "docs/essais/ocr" / f, CFG) == ["dark"] * 3


def test_element_non_calibre_jamais_rendu():
    from PIL import Image
    bleu = Image.new("RGB", (1280, 720), (40, 110, 230))          # teinte ≈ 218°
    assert elements_hud.lire_losanges(bleu, {**CFG, "non_calibres": ["water"]}) == [None] * 3
    assert elements_hud.lire_losanges(bleu, CFG) == ["water"] * 3      # 28/12 : Eau calibrée sur image réelle (gddIP437qdg)


def test_fiches_du_depot_propres():
    assert check_fiches.controler() == []
