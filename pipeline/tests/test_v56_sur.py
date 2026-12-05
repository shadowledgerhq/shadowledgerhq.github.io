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


def run(vid, rc, element, conf="a_verifier", source="video-complete"):
    return {"video_id": vid, "mode": "gb", "team": None, "score": rc, "element": element, "confidence": conf, "exact": False,
            "channel_id": "c", "channel_title": "C", "score_source": source, "stage": None, "notes": [], "published_at": "2026-12-04T10:00:00Z",
            "_contradiction": False}


def test_run_provisoire_du_meme_groupe_plus_faible_n_invalide_pas_la_ligne():
    """Short re-publié (même RC, même élément) ou run plus faible du même groupe : ne peut ni s'additionner ni remplacer la sûre."""
    import classement
    sure = run("a", 175, "fire", "sur")
    assert classement._dominee(run("b", 175, "fire", source="titre"), [sure]) is True
    assert classement._dominee(run("b", 170, "fire", source="titre"), [sure]) is True
    assert classement._dominee(run("b", 180, "fire", source="titre"), [sure]) is False       # plus forte : pourrait remplacer
    assert classement._dominee(run("b", 170, "dark", source="titre"), [sure]) is False       # autre groupe : s'ajouterait
    assert classement._dominee(run("b", 170, None, source="titre"), [sure]) is False         # élément inconnu : jamais écartée


def test_balayage_requis_seulement_sans_results_lu():
    import pc_fin
    cfg = {}
    hud = {"video_id": "v", "mode": "gb", "score": None, "score_source": None, "detail": {"ecran": "combat"}}
    titre = {"video_id": "v", "mode": "gb", "score": 205, "score_source": "titre", "detail": {}}
    results = {"video_id": "v", "mode": "gb", "score": 205, "score_source": "video-complete", "detail": {}}
    assert pc_fin.balayage_requis([hud, titre], "v", cfg) is True          # WERAD : HUD + titre, aucun Results
    assert pc_fin.balayage_requis([hud, titre, results], "v", cfg) is False
    assert pc_fin.balayage_requis([results], "autre", cfg) is True
    assert pc_fin.balayage_requis([hud], "v", {"gb": {"fiabilite_fin": {"balayage": False}}}) is False


def test_balayer_results_trouve_l_ecran_dans_le_trou_et_lit_ses_voisines(monkeypatch):
    import pc_lecture
    appels = {}
    class Outils:
        def images(self, chemin, segments, dossier, prefixe="f", hauteur=None):
            appels["segments"] = segments
            return [(t, f"/inexistant/{t}.png") for t in range(0, 30, 3)]
    monkeypatch.setattr(pc_lecture, "_ocr_image", lambda outils, png, *a, **k: "RESULT" if png.endswith("/21.png") else "")
    monkeypatch.setattr(pc_lecture.ocr_ecrans, "detecter", lambda texte: "gb_results" if texte == "RESULT" else None)
    monkeypatch.setattr(pc_lecture, "lire_results_gb", lambda *a, **k: (["L"], 40, 21, 80))
    journal = []
    lectures, n, t = pc_lecture.balayer_results("v", {}, Outils(), {"pc": {"images": {}}}, "x", "/tmp", 30, "eng", journal.append, None, "video-complete", pas=3)
    assert appels["segments"] == [(0, 30, 3)] and t == 21 and lectures == ["L"] and n == 8 + 40
    # aucun écran : rien, et le journal le dit
    monkeypatch.setattr(pc_lecture.ocr_ecrans, "detecter", lambda texte: None)
    assert pc_lecture.balayer_results("v", {}, Outils(), {"pc": {"images": {}}}, "x", "/tmp", 30, "eng", journal.append, None, "video-complete") == ([], 10, None)
    assert "aucun écran Results" in journal[-1]


def sng(**kw):
    """SNG rKg3N0mbB1s : titre « RC: 386 » = 195 + 191 ; run 195 sans Final Score (tronqué), HUD de fin ≥ 52,45 T."""
    d195 = {**PLAY, "rc_images": 4, "final_images": 0, "rc_texte": [386], "votes": {"rage_count": [[195, 4]]}}
    d195.update(kw.pop("detail", {}))
    a = lec("s", 195, None, detail=d195, notes=kw.pop("notes", ["Final Score implausible écarté : 90696962246", "contrôle sans Hunter Rank : Final Score illisible"]), **kw)
    b = lec("s", 191, 44_962_347_304_953, detail={**PLAY, "rc_images": 10, "final_images": 10, "rc_texte": [386],
            "votes": {"rage_count": [[191, 10]], "final_score": [[44962347304953, 10]]}}, notes=["lecture fusionnée (10 images)"])
    hud = {"video_id": "s", "mode": "gb", "score": None, "score_source": None, "confidence": "a_verifier", "notes": [],
           "detail": {"ecran": "combat", "hud_points": 52_453_301_289_950, "chrono_hud": 0.94}}
    return a, b, hud


def test_total_du_titre_confirme_la_run_au_final_score_illisible():
    import preuves_gb as pg
    from test_v54_preuves_gb import AUTRES, CONFIG
    a, b, hud = sng()
    sortie = pg.appliquer(AUTRES + [a, b, hud], CONFIG)
    r = next(x for x in sortie if x["score"] == 195)
    assert r["confidence"] == "sur" and "= 386 du titre/description" in r["notes"][-1] and r["exact"] is False


def test_total_du_titre_ne_correspond_pas_reste_a_verifier():
    import preuves_gb as pg
    from test_v54_preuves_gb import AUTRES, CONFIG
    a, b, hud = sng(detail={"rc_texte": [390]})
    assert next(x for x in pg.appliquer(AUTRES + [a, b, hud], CONFIG) if x["score"] == 195)["confidence"] == "a_verifier"


def test_total_du_titre_sans_hud_de_fin_ou_hud_incoherent_reste_a_verifier():
    import preuves_gb as pg
    from test_v54_preuves_gb import AUTRES, CONFIG
    a, b, hud = sng()
    assert next(x for x in pg.appliquer(AUTRES + [a, b], CONFIG) if x["score"] == 195)["confidence"] == "a_verifier"       # pas de borne basse
    hud["detail"]["hud_points"] = 9_000_000_000_000_000                      # Points HUD >> RC 195 : lecture incohérente
    assert next(x for x in pg.appliquer(AUTRES + [a, b, hud], CONFIG) if x["score"] == 195)["confidence"] == "a_verifier"


def test_total_du_titre_rc_peu_lu_ou_autre_contradiction_reste_a_verifier():
    import preuves_gb as pg
    from test_v54_preuves_gb import AUTRES, CONFIG
    a, b, hud = sng(detail={"rc_images": 2, "votes": {"rage_count": [[195, 2]]}})
    assert next(x for x in pg.appliquer(AUTRES + [a, b, hud], CONFIG) if x["score"] == 195)["confidence"] == "a_verifier"
    a, b, hud = sng(notes=["écart titre/écran : titre 194"])
    assert next(x for x in pg.appliquer(AUTRES + [a, b, hud], CONFIG) if x["score"] == 195)["confidence"] == "a_verifier"
