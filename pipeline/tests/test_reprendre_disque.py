import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fusion_pc


def test_ajout_manuel_arrive_pendant_le_passage_n_est_pas_efface():
    memoire = {"a": {"status": "en_cours", "relecture_manuelle": 10}}
    disque = {"a": {"status": "en_cours", "relecture_manuelle": 10}, "zoro": {"status": "en_cours", "pc_needed": True}}
    assert fusion_pc.reprendre_disque(memoire, disque) == 1 and "zoro" in memoire


def test_relecture_plus_recente_sur_disque_l_emporte():
    memoire = {"a": {"status": "termine", "relecture_manuelle": 10}, "b": {"status": "termine", "relecture_manuelle": 3}}
    disque = {"a": {"status": "en_cours", "relecture_manuelle": 11}, "b": {"status": "termine", "relecture_manuelle": 3}}
    assert fusion_pc.reprendre_disque(memoire, disque) == 1
    assert memoire["a"]["status"] == "en_cours" and memoire["b"]["status"] == "termine"


def test_rien_a_reprendre():
    m = {"a": {"status": "termine"}}
    assert fusion_pc.reprendre_disque(m, {"a": {"status": "en_cours"}}) == 0 and m["a"]["status"] == "termine"


if __name__ == "__main__":
    for nom, fn in sorted(globals().items()):
        if nom.startswith("test_"):
            fn(); print("ok", nom)


def test_jeton_relecture_pose_pendant_le_passage():
    import fusion_pc
    memoire = {"v": {"status": "en_cours", "pc_needed": False}}
    assert fusion_pc.reprendre_disque(memoire, {"v": {"status": "en_cours", "pc_needed": True, "relecture": "2026-12-24"}}) == 1
    assert memoire["v"]["pc_needed"] is True
    memoire = {"v": {"relecture": "2026-12-24", "pc_needed": False}}
    assert fusion_pc.reprendre_disque(memoire, {"v": {"relecture": "2026-12-24", "pc_needed": True}}) == 0
