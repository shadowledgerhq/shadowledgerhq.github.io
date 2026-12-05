"""v54 : promotion `a_verifier` -> `sur` d'un Results GB par preuves convergentes (pipeline/preuves_gb.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import preuves_gb as pg  # noqa: E402

CONFIG = {"gb": {"coherence_rc": {"actif": True}}}


def lec(vid, rc, deg, source="video-complete", chaine=None, notes=None, detail=None, conf="a_verifier"):
    return {"video_id": vid, "channel_id": chaine or vid, "mode": "gb", "score": rc, "damage": deg, "score_source": source,
            "confidence": conf, "exact": False, "notes": list(notes or []), "detail": dict(detail or {})}


# 3 AUTRES chaînes de la semaine 2026-12-03 : calibrent la courbe sans la vidéo testée
AUTRES = [lec("a", 205, 96_300_000_000_000, "titre"), lec("b", 175, 18_000_000_000_000, "titre"),
          lec("d", 172, 15_312_361_051_741)]
PLAY = {"play_time": "03:00"}


def willian(**kw):
    d = {**PLAY, "rc_images": 1, "final_images": 1, "rc_texte": [205], "votes": {"rage_count": [[205, 1]], "final_score": [[97203285808788, 1]]}}
    d.update(kw.pop("detail", {}))
    return lec("w", 205, 97_203_285_808_788, detail=d, notes=kw.pop("notes", ["contrôle sans Hunter Rank : boss illisible"]), **kw)


def promu(l, autres=AUTRES):
    sortie = pg.appliquer(autres + [l], CONFIG)
    return next(x for x in sortie if x["video_id"] == l["video_id"])


def test_titre_ecran_courbe_promeut_sans_exactitude():
    r = promu(willian())
    assert r["confidence"] == "sur" and r["exact"] is False and r["detail"]["damage_exact"] is False
    assert r["notes"][-1].startswith("promu sûr (preuves convergentes v54)") and "titre/description" in r["notes"][-1]


def test_sans_titre_une_seule_image_reste_a_verifier():
    assert promu(willian(detail={"rc_texte": []}))["confidence"] == "a_verifier"


def test_titre_different_de_l_ecran_jamais_promu():
    assert promu(willian(detail={"rc_texte": [204]}))["confidence"] == "a_verifier"


def test_rc_hors_courbe_jamais_promu():
    """RC 7 lu pour 188 (JypGHz1DBZg) : même égal au titre, la courbe le refuse."""
    l = lec("w", 7, 37_000_000_000_000, detail={**PLAY, "rc_images": 1, "rc_texte": [7], "votes": {"rage_count": [[7, 1]]}})
    assert promu(l)["confidence"] == "a_verifier"


def test_courbe_non_calibree_pas_de_promotion():
    assert pg.appliquer(AUTRES[:2] + [willian()], CONFIG)[-1]["confidence"] == "a_verifier"


def test_la_courbe_ne_se_calibre_pas_sur_la_meme_chaine():
    memes = [lec(v, rc, deg, "titre", chaine="X") for v, rc, deg in
             (("a", 205, 96_300_000_000_000), ("b", 175, 18_000_000_000_000), ("d", 172, 15_312_361_051_741))]
    assert promu(willian(), memes)["confidence"] == "a_verifier"


def test_images_nombreuses_malgre_conflit_du_player_score():
    """xwvJCnBHrqU : RC x5, Final x6, Player's Score en conflit (6 valeurs), pas de titre exploitable."""
    d = {**PLAY, "rc_images": 5, "final_images": 6, "rc_texte": [],
         "votes": {"rage_count": [[172, 5], [170, 1]], "final_score": [[15_312_361_051_741, 6]]}}
    l = lec("x", 172, 15_312_361_051_741, detail=d, notes=["écart OCR zone/image : rage_count", "lecture fusionnée (6 images)", "compteur animé",
                                                             "conflit de lecture : player_score"])
    r = promu(l, AUTRES[:2] + [lec("c", 205, 97_203_285_808_788)])
    assert r["confidence"] == "sur" and "6 images" in r["notes"][-1]


def test_valeur_plus_haute_votee_bloque():
    d = {**PLAY, "rc_images": 5, "final_images": 6, "votes": {"rage_count": [[172, 5], [175, 1]], "final_score": [[15_312_361_051_741, 6]]}}
    l = lec("x", 172, 15_312_361_051_741, detail=d)
    assert promu(l)["confidence"] == "a_verifier"


def test_somme_fausse_ou_note_inconnue_bloque():
    for note in ("contrôle GB : somme 1 ≠ Final Score 2", "RC choisi par cohérence avec les dégâts : 205 (attendu ≈ 205)",
                 "publiée juste après le reset : semaine précédente ?", "écart titre/écran : 204", "note inconnue"):
        assert promu(willian(notes=[note]))["confidence"] == "a_verifier", note


def test_hud_superieur_au_rc_bloque():
    assert promu(willian(detail={"hud_rage_count": 210}))["confidence"] == "a_verifier"


def test_final_score_ou_play_time_absent_bloque():
    assert promu(willian(detail={"play_time": None}))["confidence"] == "a_verifier"
    l = willian()
    l["damage"] = None
    assert promu(l)["confidence"] == "a_verifier"


def test_titre_seul_et_hud_jamais_promus_et_sur_inchange():
    titre = lec("t", 205, 96_300_000_000_000, "titre")
    assert promu(titre)["confidence"] == "a_verifier"
    deja = willian(conf="sur")
    assert promu(deja) is deja


def test_inactif_si_coherence_inactive():
    assert pg.appliquer(AUTRES + [willian()], {"gb": {}})[-1]["confidence"] == "a_verifier"


def test_depart_guide_par_le_chrono_du_hud():
    """qXP0zbsJjxw : HUD à chrono 82 s à t = 120, aucun Results : recherche à partir de 120 + 82 − 3 = 199."""
    import pc_lecture
    hud = {"video_id": "q", "t": 120, "detail": {"ecran": "combat", "chrono_hud": 82}}
    assert pc_lecture.departs_guides([hud], "q", [], 15, {}) == [(199, True)]
    assert pc_lecture.departs_guides([hud], "q", [150], 15, {}) == []                 # Results déjà lu dans la fenêtre
    assert pc_lecture.departs_guides([hud], "autre", [], 15, {}) == []
    fin = {"video_id": "q", "t": 120, "detail": {"ecran": "combat", "chrono_hud": 4}}
    assert pc_lecture.departs_guides([fin], "q", [], 15, {}) == []                    # chrono <= 15 : déjà géré
    assert pc_lecture.departs_guides([{**hud, "detail": {"ecran": "combat", "chrono_hud": 300}}], "q", [], 15, {}) == []


def test_verification_manuelle_datee():
    import verifications as vf
    l = lec("p", 175, 18_000_000_000_000, "titre")
    v = [{"video_id": "p", "mode": "gb", "score": 175, "final_score": 18_045_346_236_195, "source": "captures", "date": "2026-12-04"}]
    r = vf.appliquer([l], v)[0]
    assert r["confidence"] == "sur" and r["damage"] == 18_045_346_236_195 and "vérifié par Alexis (captures, 2026-12-04)" in r["notes"][-1]
    assert vf.appliquer([lec("p", 174, 1, "titre")], v)[0]["confidence"] == "a_verifier"      # RC différent : jamais écrasé


# Vérité terrain d'Alexis (04/12/2026, captures de l'écran Results) : le pipeline doit retrouver ces valeurs SANS surcharge manuelle.
TEXTE_EN_RIMURU = """Results Play Time 03:00
Dargo, the Horn of the Azure Sea
Player's Score 14,475,948,690,123
Successor Score 1,084,701,462,484
Hunter Rank
19,865,704,256,349
664,067,430,229
525,922,621,833
419,791,386,874
283,047,890,400
185,757,579,367
Final Score Rage Count
37,505,021,315,659 188"""
META = {"video_id": "J", "channel_id": "c", "channel_title": "c", "published_at": "2026-12-03T11:00:38Z", "lang": "en",
        "mode_guess": ["gb"], "title": ""}


def test_ecran_en_propre_rimuru_lu_sur_a_la_premiere_image():
    import ocr_ecrans
    from donnees import charger_config
    l = ocr_ecrans.lectures_depuis_texte(TEXTE_EN_RIMURU, META, charger_config(), "video-complete", 262, None)[0]
    assert (l["score"], l["damage"], l["detail"]["player_score"]) == (188, 37_505_021_315_659, 14_475_948_690_123)


def test_ecran_pt_raiden_reconnu_mais_valeurs_seulement_par_zones():
    """pqw3q_sOO9U : Results portugais reconnu (`gb_results_partiel`) ; sans lecture de zones aucune valeur n'est tirée du texte
    (175 / 18 045 346 236 195 dépendent donc entièrement de l'OCR par zones sur la vraie image : à rejouer sur le PC)."""
    import ocr_ecrans
    from donnees import charger_config
    t = "Resultado Tempo de Progresso 03:00\nDargo, o Chifre do Mar Azul\nPontuação do Jogador\nRank do Caçador\nNovo Recorde Quebrado!\nPontuação Final Número de Fúrias\nTentar de Novo Sair"
    assert ocr_ecrans.detecter(t) == "gb_results_partiel"
    assert ocr_ecrans.lectures_depuis_texte(t, {**META, "lang": "pt"}, charger_config(), "video-complete", 92, None)[0]["score"] is None


def test_diagnostic_auto_ids_et_rien_a_publier(tmp_path, monkeypatch):
    import pc
    cfg = {"pc": {"diagnostic_auto": {"videos": ["a", "b"]}}}
    assert pc.diagnostic_auto_ids(cfg) == {"a", "b"} and pc.diagnostic_auto_ids({}) == set()
    monkeypatch.setattr(pc, "DOSSIER_DIAG", tmp_path)
    assert pc.publier_diagnostic_auto(cfg, lambda ids: {}, None, journal=lambda m: None) == []


def test_boss_dargo_reconnu_en_en_et_pt_meme_avec_ocr_abime():
    """Le boss de la semaine 2026-12-03 est Dargo : absent de `boss_noms`, tout Results GB restait « boss illisible » (RaidenShadow)."""
    import ocr_ecrans
    from donnees import charger_config
    c = charger_config()
    for t in ("Dargo, he Horn of e Azure Sea - i oe.", "Dargo, the Horn of the Azure Sea", "Dargo, o Chifre do Mar Azul"):
        assert ocr_ecrans.boss_connu(t, c)
    assert ocr_ecrans.boss_connu("Temple Altar", c) is None
    import classement
    assert classement.boss_id("Dargo the Horn of the Azure Sea", c) == classement.boss_id("Dargo o Chifre do Mar Azul", c) == "dargo"


def test_raiden_results_pt_sur_apres_reconnaissance_du_boss():
    """Lecture réelle du PC (05/12) : RC 175 sur 4 images, Final 18 045 346 236 195 sur 5, Player's Score sur 5, 5 Hunter Rank sur 6 :
    seul le boss manquait ; la somme exacte (avec le rang 3 = 452 214 872 812, capture d'Alexis) vaut le Final Score."""
    import ecrans
    from donnees import charger_config
    d = {"play_time": "03:00", "rc_images": 4, "final_images": 5, "player_score": 6_526_317_053_761, "successor_score": None,
         "hunter_ranks": [8_980_527_081_632, 1_329_931_409_872, None, 384_250_681_140, 280_520_143_202, 91_584_993_776],
         "votes": {"rage_count": [[175, 4]]}}
    lec = {"damage": 18_045_346_236_195, "score": 175, "detail": d, "stage": "Dargo o Chifre do Mar Azul"}
    assert ecrans.controle_results_sans_hunter_rank(lec, None, charger_config())[0] is True
    assert ecrans.controle_results_sans_hunter_rank({**lec, "stage": None}, None, charger_config())[0] is False
    assert 6_526_317_053_761 + sum(x for x in d["hunter_ranks"] if x) + 452_214_872_812 == 18_045_346_236_195


def test_element_hors_faiblesses_du_boss_jamais_sur():
    import elements
    cfg = {"gb": {"faiblesses_boss": {"2026-12-03": {"elements": ["dark", "fire"]}}}, "elements_hud": {"non_fiables_avant_relecture": ["water"]}}
    def run(el, src="ecran", mode="gb"):
        return {"mode": mode, "element": el, "element_source": src, "notes": [], "detail": {"hunter_ids": ["h"]}}
    eau, feu, titre, inconnu = run("water"), run("fire"), run("water", "titre"), run(None, None)
    elements.controler_faiblesses([eau, feu, titre, inconnu], "2026-12-03", cfg)
    assert eau["_contradiction"] and "autre semaine probable" in eau["notes"][0]
    assert not any(r.get("_contradiction") for r in (feu, titre, inconnu))
    autre = run("water")
    elements.controler_faiblesses([autre], "2026-11-26", cfg)          # semaine non configurée : aucun effet
    assert not autre.get("_contradiction")


def test_etiquette_hud_water_non_fiable_ne_demote_pas():
    import elements
    cfg = {"gb": {"faiblesses_boss": {"2026-12-03": {"elements": ["dark", "fire"]}}}, "elements_hud": {"non_fiables_avant_relecture": ["water"]}}
    r = {"mode": "gb", "element": "water", "element_source": "ecran", "notes": [], "detail": {}}
    elements.controler_faiblesses([r], "2026-12-03", cfg)
    assert not r.get("_contradiction")


def test_teinte_des_tenebres_d_ahmad_n_est_plus_de_l_eau():
    """HUD qXP0zbsJjxw (Ténèbres confirmé par Alexis) : teintes mesurées 247-252°."""
    import elements_hud
    from donnees import charger_config
    t = charger_config()["elements_hud"]["teintes"]
    assert {elements_hud.classer_teinte(h, t) for h in (247, 248, 249, 252)} == {"dark"}
    assert elements_hud.classer_teinte(50, t) == "light" and elements_hud.classer_teinte(4, t) == "fire"


def test_poc_titre_autre_mode_note_sans_rejet():
    import elements
    cfg = {"poc": {"autres_modes_titre": ["deep containment zone"]}}
    a = {"mode": "poc", "video_id": "A", "notes": []}
    b = {"mode": "poc", "video_id": "B", "notes": []}
    g = {"mode": "gb", "video_id": "A", "notes": []}
    elements.controler_mode_titre([a, b, g], {"A": "Tier 4 Igris | Deep Containment Zone", "B": "POC tier 17"}, cfg)
    assert a["_contradiction"] and "Deep Containment Zone".lower() in a["notes"][0].lower()
    assert "_contradiction" not in b and not b["notes"] and "_contradiction" not in g


def test_note_promue_etiquetee_par_run_sur_ligne_a_verifier():
    """05/12 : la note « promu sûr » d'une run ne doit pas se lire comme la ligne promue (cas SNG rKg3N0mbB1s)."""
    import classement as cl

    def run(vid, rc, notes, conf):
        return {"video_id": vid, "channel_id": "c", "channel_title": "SNG", "published_at": "2026-12-04T01:22:35+00:00", "lang": "en",
                "mode": "gb", "score": rc, "damage": None, "score_source": "video-complete", "exact": False, "confidence": conf,
                "notes": notes, "t": rc, "stage": None, "team": None, "detail": {}}
    choix = [run("v", 195, ["dégâts run 1 inconnus"], "a_verifier"), run("v", 191, ["promu sûr (preuves convergentes v54) : x"], "sur")]
    l = cl.construire_ligne(choix, False, [], "gb", "2026-12-03")
    assert l["confidence"] == "a_verifier"
    assert "run 2/2 (RC 191) : promu sûr" in l["notes"] and "ligne à vérifier" in l["notes"]
