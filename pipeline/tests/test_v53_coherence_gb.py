"""v53 : contrôle croisé Rage Count <-> dégâts du GB (pipeline/coherence_gb.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import coherence_gb as cg  # noqa: E402

CONFIG = {"gb": {"coherence_rc": {"actif": True}}}


def lec(vid, rc, deg, source="video-complete", conf="a_verifier", notes=None, detail=None):
    return {"video_id": vid, "mode": "gb", "score": rc, "damage": deg, "score_source": source, "confidence": conf,
            "exact": conf == "sur", "notes": list(notes or []), "detail": dict(detail or {})}


# paires réelles de la semaine 2026-12-03 (titres et Results)
SEMAINE = [lec("a", 205, 96_300_000_000_000, "titre"), lec("b", 175, 18_000_000_000_000, "titre"),
           lec("c", 205, 97_203_285_808_788), lec("d", 172, 15_312_361_051_741)]


def test_calibre_sur_la_semaine():
    o = cg.calibrer(SEMAINE, CONFIG)
    assert o is not None and abs(cg.attendu(36_716_078_012_799, o, CONFIG) - 188) < 1


def test_pas_de_courbe_avec_trop_peu_de_paires():
    assert cg.calibrer(SEMAINE[:2], CONFIG) is None
    assert cg.appliquer(SEMAINE[:2], CONFIG) == SEMAINE[:2]


def test_conflit_resolu_par_les_points_du_hud():
    """JypGHz1DBZg : votes RC 188 / 7, Final Score illisible (37505), HUD 36,7T à 1,17 s de la fin -> 188, à vérifier."""
    conflit = lec("J", 188, 37505, "debut-fin", notes=["lecture fusionnée (8 images)", "conflit de lecture : rage_count"],
                  detail={"sans_score": True, "votes": {"rage_count": [[188, 1], [7, 1]]}})
    hud = {"video_id": "J", "mode": "gb", "score": None, "damage": 36_716_078_012_799, "score_source": None, "notes": [],
           "detail": {"ecran": "combat", "hud_points": 36_716_078_012_799, "hud_rage_count": 160}}
    sortie = cg.appliquer(SEMAINE + [conflit, hud], CONFIG)
    r = next(l for l in sortie if l["video_id"] == "J" and l["score"] is not None)
    assert r["score"] == 188 and r["confidence"] == "a_verifier" and not r["detail"].get("sans_score")
    assert r["damage"] == 36_716_078_012_799 and r["detail"]["damage_source"] == "hud" and r["detail"]["damage_exact"] is False
    assert "conflit de lecture : rage_count" not in r["notes"]
    assert any(n.startswith("RC choisi par cohérence") for n in r["notes"])


def test_conflit_sans_candidat_unique_reste_sans_score():
    conflit = lec("K", 188, 36_716_078_012_799, notes=["conflit de lecture : rage_count"],
                  detail={"sans_score": True, "votes": {"rage_count": [[188, 1], [187, 1]]}})
    sortie = cg.appliquer(SEMAINE + [conflit], CONFIG)
    assert next(l for l in sortie if l["video_id"] == "K")["detail"]["sans_score"] is True


def test_lecture_sure_hors_courbe_retrogradee():
    """MowlbyeKBJo (26/11) : 903 lu pour 203 avec 86,3T."""
    faux = lec("M", 903, 86_300_000_000_000, conf="sur")
    r = next(l for l in cg.appliquer(SEMAINE + [faux], CONFIG) if l["video_id"] == "M")
    assert r["confidence"] == "a_verifier" and any(n.startswith("RC incohérent") for n in r["notes"])


def test_lecture_coherente_annotee_et_idempotente():
    une = cg.appliquer(SEMAINE, CONFIG)
    deux = cg.appliquer(une, CONFIG)
    assert all(sum(n.startswith("RC cohérent") for n in l["notes"]) == 1 for l in deux)
    assert all(l["confidence"] == "a_verifier" for l in deux)


def test_interrupteur():
    assert cg.appliquer(SEMAINE, {"gb": {"coherence_rc": {"actif": False}}}) == SEMAINE
