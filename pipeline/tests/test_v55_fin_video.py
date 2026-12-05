"""v55 : fiabiliser la lecture du Results GB vu seulement en fin de vidéo (pipeline/pc_fin.py).
Références vérifiées par Alexis (data/verifications_alexis.json, captures du 04/12/2026) :
pqw3q_sOO9U RaidenShadow 175 RC / Final Score 18 045 346 236 195 ; JypGHz1DBZg not rimuru play 188 RC / Final Score 37 505 021 315 659."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pc_fin  # noqa: E402
import preuves_gb  # noqa: E402
import verifications  # noqa: E402

CONFIG = {"gb": {"coherence_rc": {"actif": True}}}
REF = {v["video_id"]: v for v in json.loads((Path(__file__).resolve().parents[2] / "data" / "verifications_alexis.json").read_text("utf-8"))}


def lec(vid, rc, deg, source="debut-fin", chaine=None, detail=None, notes=None, conf="a_verifier"):
    return {"video_id": vid, "channel_id": chaine or vid, "mode": "gb", "score": rc, "damage": deg, "score_source": source,
            "confidence": conf, "exact": False, "notes": list(notes or []), "detail": dict(detail or {})}


# semaine : 3 autres chaînes calibrent la courbe RC <-> dégâts
AUTRES = [lec("a", 205, 96_300_000_000_000), lec("b", 172, 15_312_361_051_741), lec("c", 188, 37_000_000_000_000, "titre")]
J, P = REF["JypGHz1DBZg"], REF["pqw3q_sOO9U"]


def hud(vid, rc):
    return lec(vid, None, None, None, detail={"ecran": "combat", "hud_rage_count": rc})


def test_references_sur_la_courbe():
    """Les deux valeurs d'Alexis tombent sur la courbe RC <-> dégâts calibrée sur d'autres vidéos (sinon la courbe serait fausse)."""
    o = pc_fin.coherence_gb.calibrer(AUTRES, CONFIG)
    for v in (J, P):
        assert abs(v["score"] - pc_fin.coherence_gb.attendu(v["final_score"], o, CONFIG)) < 1.0


def test_fin_a_lire_sans_results_couvrant_la_fin():
    assert pc_fin.fin_a_lire([hud("J", 160)], "J", 270, CONFIG) is True
    assert pc_fin.fenetre_fin(270, CONFIG) == (258, 0.5)


def test_fin_deja_couverte_pas_de_relecture():
    couvert = lec("J", 188, J["final_score"], detail={"t_fin": 269, "rc_images": 4})
    assert pc_fin.fin_a_lire([couvert], "J", 270, CONFIG) is False
    peu = lec("J", 188, J["final_score"], detail={"t_fin": 269, "rc_images": 1})
    assert pc_fin.fin_a_lire([peu], "J", 270, CONFIG) is True


def test_rc_du_hud_de_fin_rejete_pour_pqw3q():
    """150 (RC du HUD de fin) lu comme RC de l'écran pour pqw3q_sOO9U : retiré du vote, jamais remplacé."""
    img = lec("pqw3q_sOO9U", 150, P["final_score"], "video-complete")
    sortie = pc_fin.rejeter_incoherents([img], [hud("pqw3q_sOO9U", 160)] + AUTRES, "pqw3q_sOO9U", CONFIG)[0]
    assert sortie["score"] is None and sortie["detail"]["rc_rejete"] == 150 and "RC rejeté du vote" in sortie["notes"][-1]


def test_rc_hors_courbe_rejete_et_bon_rc_garde():
    mauvais = lec("JypGHz1DBZg", 7, J["final_score"])
    bon = lec("JypGHz1DBZg", 188, J["final_score"])
    s = pc_fin.rejeter_incoherents([mauvais, bon], AUTRES, "JypGHz1DBZg", CONFIG)
    assert s[0]["score"] is None and "hors courbe" in s[0]["notes"][-1]
    assert s[1]["score"] == 188 and s[1]["notes"] == []


def test_rc_tronque_par_rapport_au_titre():
    titre = lec("JypGHz1DBZg", 188, None, "titre")
    s = pc_fin.rejeter_incoherents([lec("JypGHz1DBZg", 88, None)], [titre], "JypGHz1DBZg", CONFIG)
    assert s[0]["score"] is None and "tronqué" in s[0]["notes"][-1]
    assert pc_fin.rejeter_incoherents([lec("JypGHz1DBZg", 188, None)], [titre], "JypGHz1DBZg", CONFIG)[0]["score"] == 188


def test_valeur_verifiee_par_alexis_jamais_touchee():
    v = lec("JypGHz1DBZg", 7, J["final_score"], detail={"verifie_alexis": "2026-12-04"})
    assert pc_fin.rejeter_incoherents([v], AUTRES, "JypGHz1DBZg", CONFIG)[0] is v


def test_surcharge_alexis_ne_remplace_jamais_un_autre_rc():
    """Un RC lu différent de la vérité d'Alexis n'est pas écrasé par la surcharge (note d'écart, pas de promotion)."""
    verifs = verifications.charger()
    faux = lec("JypGHz1DBZg", 160, J["final_score"], "video-complete")
    assert verifications.appliquer([faux], verifs)[0]["score"] == 160
    juste = lec("pqw3q_sOO9U", 175, P["final_score"], "video-complete")
    r = verifications.appliquer([juste], verifs)[0]
    assert r["confidence"] == "sur" and r["score"] == 175 and any("vérifié par Alexis" in n for n in r["notes"])


def test_securite_inchangee_une_image_sans_titre_reste_a_verifier():
    """Le seuil n'est pas baissé : RC lu sur UNE image, sans titre, jamais promu `sûr` par les preuves."""
    l = lec("JypGHz1DBZg", 188, J["final_score"], "video-complete",
            detail={"play_time": "03:00", "rc_images": 1, "final_images": 1, "rc_texte": [], "votes": {"rage_count": [[188, 1]]}})
    assert preuves_gb.appliquer(AUTRES + [l], CONFIG)[-1]["confidence"] == "a_verifier"


def test_idempotent():
    img = lec("pqw3q_sOO9U", 150, P["final_score"], "video-complete")
    une = pc_fin.rejeter_incoherents([img], [hud("pqw3q_sOO9U", 160)] + AUTRES, "pqw3q_sOO9U", CONFIG)
    deux = pc_fin.rejeter_incoherents(une, [hud("pqw3q_sOO9U", 160)] + AUTRES, "pqw3q_sOO9U", CONFIG)
    assert une == deux


def test_passe_dense_declenchee_en_fin_de_video_gb():
    """Intégration : vidéo GB sans Results détecté -> images lues au pas de 0,5 s sur les 12 dernières secondes, une seule fois."""
    import tempfile
    import pc
    import test_tri34 as T
    from donnees import charger_config
    config = charger_config()
    with tempfile.TemporaryDirectory() as tmp:
        d = T.monde(tmp)
        videos = d.videos(T.SEM)
        videos["a"].update(mode_guess=["gb"], duration="PT1M")
        videos["b"]["mode_guess"] = ["bot"]
        d.ecrire(f"runs/{T.SEM}/_videos.json", videos)
        o = T.OutilsImages({"a": {}})
        pc.lancer("daily", T.INSTANT, d, config, o)
        denses = [a for a in o.appels if a[0] == "img" and a[1] == "a" and any(len(s) == 3 and s[2] == 0.5 for s in a[2])]
        assert len(denses) == 1 and denses[0][2][0][:2] == (48, 12)


def test_verification_alexis_leve_sans_score():
    """Régression 05/12 : relevé manuel + lecture `sans_score` (conflit Final Score) -> run `sûr` classable, plus perdue."""
    l = {"video_id": "X", "mode": "gb", "score": 188, "confidence": "a_verifier", "notes": [], "detail": {"sans_score": True}}
    v = [{"video_id": "X", "mode": "gb", "score": 188, "final_score": 5, "source": "s", "date": "2026-12-04"}]
    out = verifications.appliquer([l], v)[0]
    assert out["confidence"] == "sur" and not out["detail"].get("sans_score")
