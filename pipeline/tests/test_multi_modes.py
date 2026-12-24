"""23/12 : vidéo à plusieurs modes (Willian DgJ9oZz6L_Y) : le BoI (mode non suivi) ne donne ni palier POC ni départ GB."""
import json
from pathlib import Path

from pc_lecture import departs_chapitres
from scores import chapitres
from tri1 import lectures_texte

CONFIG = json.loads((Path(__file__).parents[1] / "config" / "etape1.json").read_text(encoding="utf-8"))
TITRE = "PoC 19,20R Dark / BoI Sjw 34R / GB 108T Light 204(5)RC / Solo Leveling Arise / First Week Guide"
DESC = """0:00 Start
0:11 PoC 19R Dark run
2:43 PoC 19R Dark set
3:53 PoC 20R Dark run
6:22 PoC 20R Dark set
7:17 BOI SJW Run
8:16 22R Start
12:56 BOI SJW Set
13:27 GB Light run
16:57 GB Light set
"""
META = {"video_id": "DgJ9oZz6L_Y", "channel_id": "c", "channel_title": "Willian", "title": TITRE, "lang": "ko",
        "published_at": "2026-12-23T20:08:49Z", "mode_guess": ["gb", "poc"], "chapitres": chapitres(DESC)}


def test_chaque_mode_lit_son_segment():
    lectures = {l["mode"]: l for l in lectures_texte(META, [("titre", TITRE), ("description", DESC)], CONFIG)[0]}
    assert lectures["poc"]["detail"]["palier"] == 20
    assert lectures["gb"]["score"] == 204 and lectures["gb"]["damage"] == 108e12


def test_chapitre_boi_sans_nom_de_mode_ignore():
    lectures = lectures_texte({**META, "title": "x", "mode_guess": ["poc"]}, [("description", DESC)], CONFIG)[0]
    assert lectures[0]["detail"]["palier"] == 20


def test_results_gb_cherche_seulement_a_la_fin_du_chapitre_gb():
    assert departs_chapitres(META, [], 1089, CONFIG) == [(997, True)]
    assert 997 < 1020 <= 997 + CONFIG["gb"].get("recherche_results_s", 30)      # écran réel à 1020 s, après le chapitre (1017 s)


def test_element_du_poc_nannonce_pas_une_2e_run_gb():
    from nb_runs import annonces
    assert annonces(META, [], CONFIG) == []


def test_total_des_deux_groupes_apres_results_nest_pas_un_compteur_anime():
    from ocr_ecrans import fusionner_results
    complet = {"rage_count": 204, "final_score": 103888924851118}
    par_t = [[1020, complet], [1021, complet], [1022, complet], [1025, {"rage_count": 425}], [1026, {"rage_count": 425}]]
    lec = {"video_id": "v", "mode": "gb", "score_source": "debut-fin", "t": 1025, "score": 425, "damage": 103888924851118,
           "notes": [], "exact": False, "confidence": "a_verifier", "detail": {"par_t": par_t}}
    res, = fusionner_results([lec], CONFIG)
    assert res["score"] == 204 and res["damage"] == 103888924851118


def test_images_dun_passage_interrompu_publiees(tmp_path, monkeypatch):
    import pc
    diag = tmp_path / "diag"
    diag.mkdir()
    (diag / "Dg_J9_tri3_1020_gb_results.txt").write_text("x", encoding="utf-8")
    vus = []
    monkeypatch.setattr(pc, "DOSSIER_DIAG", diag)
    monkeypatch.setattr(pc, "publier_essai", lambda *a, **k: vus.append(1) or ["f"])
    monkeypatch.setattr(pc, "Outils", lambda c: None)
    pc.publier_diagnostic_auto(CONFIG, lambda ids: vus.append(ids), journal=lambda m: None)
    assert vus[0] == ["Dg_J9"]
