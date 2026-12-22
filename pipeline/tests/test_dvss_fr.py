"""22/12/2026 : client français (DVSS FF 2qFTXXUryJo) : « Reine des fourmis » = même boss que Queen Ant ; « Darck Team » = Ténèbres."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import classement
import elements

CFG = json.load(open(Path(__file__).resolve().parents[1] / "config" / "etape1.json"))


def test_boss_fr_meme_identifiant():
    assert classement.boss_id("Reine des fourmis", CFG) == classement.boss_id("Queen Ant", CFG) == "queen_ant"


def test_titre_darck_est_tenebres():
    assert elements.elements_du_titre("84.4T Darck Team (GUILD BOSS) Solo leveling  arise RECORD 200 RC ", CFG) == ["dark"]


def test_tolerance_elargie_sous_1_5e13():
    import coherence_gb
    ordo = coherence_gb.reglages(CFG)["ordonnee"] - 3
    att = coherence_gb.attendu(6.854604400137e12, ordo, CFG)
    base = {"mode": "gb", "damage": 6854604400137, "confidence": "sur", "notes": [], "detail": {}}
    assert coherence_gb.controler({**base, "score": 158}, ordo, CFG)["confidence"] == "sur"
    assert coherence_gb.controler({**base, "score": 7}, ordo, CFG)["confidence"] == "a_verifier"
    haut = {**base, "damage": 3e13}
    assert coherence_gb.controler({**haut, "score": round(coherence_gb.attendu(3e13, ordo, CFG)) + 3}, ordo, CFG)["confidence"] == "a_verifier"


def test_pt_ligne_sucessor_reconnue():
    assert "Pontuação do Sucessor" in CFG["gb"]["libelles"]["pt"]["results"]["successeur"]
