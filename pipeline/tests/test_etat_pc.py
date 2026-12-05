import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import etat_pc


def test_ecartees_sans_mode_affichees():
    n = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data/pcs").mkdir(parents=True)
        (Path(tmp) / "data/pcs/pc-boulot.json").write_text(json.dumps({"passage": "2026-12-05T13:00:03+00:00", "traitees": 5, "ecartees_sans_mode": 6, "alertes": []}))
        etat_pc.RACINE = Path(tmp)
        t = etat_pc.construire(n, {"pc-perso": {"role": "principal", "vu": n - 60}}, {})
    assert "vidéos lues : 5 (+ 6 écartée(s) sans téléchargement)" in t


def test_verdict_et_erreurs():
    n = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data/pcs").mkdir(parents=True)
        (Path(tmp) / "data/pcs/pc-lycee.json").write_text(json.dumps({"passage": "2026-12-05T10:00:00+00:00", "traitees": 3, "alertes": ["yt-dlp introuvable", "ras"]}))
        etat_pc.RACINE = Path(tmp)
        t = etat_pc.construire(n, {"pc-perso": {"role": "principal", "vu": n - 60}}, {})
    assert "À corriger" in t and "yt-dlp : yt-dlp introuvable" in t and "pc perso (principal)" in t
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    ok = etat_pc.construire(n, {k: {"role": r, "vu": n - 60} for k, _, r in etat_pc.PCS}, {})
    assert "Tout va bien" in ok
