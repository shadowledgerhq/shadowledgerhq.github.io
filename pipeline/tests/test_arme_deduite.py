import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import builds


def test_arme_exclusive_unique_deduite(tmp_path):
    from PIL import Image
    import random
    img = Image.new("RGB", (100, 100))
    img.putdata([(random.randint(0, 255),) * 3 for _ in range(10000)])
    armes = {"w1": {"kind": "hunter", "hunter_id": "h1"}, "w2": {"kind": "sung_jinwoo"}}
    obs = {"unmatched": [{"owner": "hunter_1", "element": "weapons", "slot": None}], "faibles": [], "notes": []}
    h = {"position": 1, "id": "h1", "weapon": {"id": None, "level": None}}
    builds._arme_deduite(obs, h, [0, 0, 1, 1], armes, [img])
    assert h["weapon"]["id"] == "w1" and "weapons" in obs["faibles"] and not obs["unmatched"]


def test_zone_uniforme_ou_chasseur_inconnu():
    from PIL import Image
    armes = {"w1": {"kind": "hunter", "hunter_id": "h1"}}
    obs = {"unmatched": [], "faibles": [], "notes": []}
    h = {"position": 1, "id": "h1", "weapon": {"id": None, "level": None}}
    builds._arme_deduite(obs, h, [0, 0, 1, 1], armes, [Image.new("RGB", (50, 50), "black")])
    assert h["weapon"]["id"] is None
