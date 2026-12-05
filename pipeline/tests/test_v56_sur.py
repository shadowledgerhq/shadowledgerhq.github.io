"""v56 (05/12/2026) : plus de runs `sûres` sans baisser la barre : RC de titres à 2 runs, somme GB discordante tolérée si le Final Score est fiable."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tri1  # noqa: E402
from test_v54_preuves_gb import lec, promu, PLAY  # noqa: E402

SOMME = "contrôle GB : somme 21176041262288 ≠ Final Score 21276041261888"


def eden(**kw):
    """Eden(이든) JFo8vlAR5ac : titre RC 178, 2 images, somme discordante de 0,47 %."""
    d = {**PLAY, "rc_images": 2, "final_images": 2, "rc_texte": [178], "player_score": 6452522852979,
         "hunter_ranks": [11266270679991, 1877777418502, 876368921153, 452166871430, 80810313213, 170124205020],
         "votes": {"rage_count": [[178, 2]], "final_score": [[21276041261888, 2]]}}
    d.update(kw.pop("detail", {}))
    return lec("e", 178, 21_276_041_261_888, detail=d, notes=kw.pop("notes", [SOMME, "contrôle sans Hunter Rank : boss illisible"]), **kw)


def test_rc_candidats_titre_a_deux_runs():
    l = {"score": 206, "notes": ["score provisoire (titre) : 206RC", "autres candidats : 202RC", "description : 203 RC"]}
    assert tri1.rc_candidats_texte(l) == {202, 203, 206}
    assert tri1.rc_candidats_texte({"score": 175, "notes": ["autres candidats : 3:40, 18T"]}) == {175}   # chapitres / dégâts : ignorés
    assert tri1.rc_candidats_texte({"score": 175, "notes": ["autres candidats : 9999RC"]}) == {175}      # RC implausible : ignoré


def test_somme_discordante_faible_ecart_promue_si_final_stable():
    r = promu(eden())
    assert r["confidence"] == "sur" and r["exact"] is False and r["detail"]["damage_exact"] is False
    assert "somme GB discordante de 0.47 %" in r["notes"][-1]


def test_somme_discordante_final_sur_une_seule_image_reste_a_verifier():
    assert promu(eden(detail={"final_images": 1, "votes": {"rage_count": [[178, 2]], "final_score": [[21276041261888, 1]]}}))["confidence"] == "a_verifier"


def test_somme_tres_fausse_sans_titre_de_degats_reste_a_verifier():
    gros = eden(detail={"hunter_ranks": [92129459026047, 1648364933990, 1120224853032, 633703555961, 587810043127, 427724987611]})
    assert promu(gros)["confidence"] == "a_verifier"


def test_somme_tres_fausse_promue_si_le_titre_confirme_le_final_score():
    """Ahmad1195 qXP0zbsJjxw : somme +29 %, mais Final Score identique sur 4 images et titre « 96.3 T »."""
    ahmad = lec("e", 205, 96_364_870_583_862, detail={**PLAY, "rc_images": 4, "final_images": 4, "rc_texte": [205], "degats_texte": [96_300_000_000_000],
                "player_score": 28045467258009, "hunter_ranks": [92129459026047, 1648364933990, 1120224853032, 633703555961, 587810043127, 427724987611],
                "votes": {"rage_count": [[205, 4]], "final_score": [[96364870583862, 4]]}},
                notes=["contrôle GB : somme 124592754657777 ≠ Final Score 96364870583862"])
    r = promu(ahmad)
    assert r["confidence"] == "sur" and "dégâts du titre/description" in r["notes"][-1]


def test_une_autre_contradiction_bloque_toujours():
    assert promu(eden(notes=[SOMME, "écart titre/écran : titre 177"]))["confidence"] == "a_verifier"
    assert promu(eden(detail={"rc_texte": []}))["confidence"] == "a_verifier"        # ni titre ni 3 images de RC


def test_boss_lu_avec_du_bruit_ocr_est_le_meme_boss():
    """Avec ≥ 3 vidéos sûres, un libellé OCR bruité ne doit pas rendre « boss différent » une bonne run (05/12 : Ahmad1195, not rimuru play)."""
    import json
    import classement
    config = json.loads((Path(__file__).resolve().parents[1] / "config" / "etape1.json").read_text(encoding="utf-8"))
    for s in ("Dargo the Horn of the Azure Sea", "Dargo", "Dargo, the Horn of the Azure Sea 7 a:", "C he Horn of the Azure Sea , Fi"):
        assert classement.boss_id(s, config) == "dargo"
    assert classement.boss_id("Giant Statue", config) == "giant_statue"
    assert classement.boss_id("Estátua Gigante", config) == "giant_statue"
    assert classement.boss_id("Player's Score", config) == "Player's Score"      # inconnu : jamais deviné
