"""26/12 : deux PC en même temps ne doivent plus effacer la lecture l'un de l'autre dans processed.json."""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fusion_pc
import pc


def test_la_lecture_d_un_autre_pc_est_gardee():
    base = {"a": {"status": "en_cours", "pc_needed": True}, "b": {"status": "en_cours", "pc_needed": True}}
    memoire = copy.deepcopy(base)
    memoire["a"].update(status="termine", pc_needed=False)           # lue par ce PC
    memoire["b"]["hors_sujet_probable"] = True                       # simple marquage de ce PC
    disque = copy.deepcopy(base)
    disque["b"].update(status="rejete", pc_needed=False, pc={"tri2": "fait"})   # lue par l'autre PC pendant le passage
    assert fusion_pc.reprendre_disque(memoire, disque, base) == 1
    assert memoire["a"]["status"] == "termine"
    assert memoire["b"] == {"status": "rejete", "pc_needed": False, "pc": {"tri2": "fait"}, "hors_sujet_probable": True}


def test_limite_d_age_n_est_pas_un_anti_bot():
    assert not pc.est_429(RuntimeError("ERROR: Sign in to confirm your age. This video may be inappropriate"))
    assert pc.est_429(RuntimeError("ERROR: Sign in to confirm you're not a bot"))
