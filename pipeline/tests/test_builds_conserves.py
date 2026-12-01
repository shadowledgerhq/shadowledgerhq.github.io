"""v20 : un build partiel/complet n'est pas écrasé par un passage sans images (anti-bot YouTube : « pas_de_build » partout, 01/12)."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import builds as B
from test_etape2_v4 import SEM, _racine_temp


def test_build_partiel_conserve_sans_images():
    t = _racine_temp()
    cfg = B.charger_config()
    res = B.calculer(SEM, racine=t, cfg=cfg, banque=object())
    cible = next(b for b in res if b["mode"] == "bot")
    f = t / "data" / "builds" / SEM / "bot" / f"{cible['run_id']}-{cible['run_index']}.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["status"], d["sjw"] = "build_partiel", {"weapons": [{"id": "moonshadow", "level": None}]}
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    res = B.calculer(SEM, racine=t, cfg=cfg, banque=object())                        # aucune image : rien n'est remplacé
    assert json.loads(f.read_text(encoding="utf-8"))["status"] == "build_partiel"
    assert next(b for b in res if b["run_id"] == cible["run_id"])["status"] == "build_partiel"
    res = B.calculer(SEM, racine=t, cfg=cfg, banque=object(), force=True)            # même avec --force : sans image, on garde
    assert json.loads(f.read_text(encoding="utf-8"))["sjw"]["weapons"][0]["id"] == "moonshadow"
