"""v48 : pause anti-bot du PC (pc_pause.py) : plus aucun contact avec YouTube pendant la pause, qui s'allonge à chaque échec consécutif."""
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc
import pc_pause
from test_passage_pc import rapport
from test_pc import INSTANT, SEM, VTT, FauxOutils, config_sans_images, monde

T0 = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
E429 = {"b": "HTTP Error 429: Too Many Requests"}


def test_pause_s_allonge_et_se_leve(tmp_path):
    f = tmp_path / "p.json"
    assert pc_pause.jusqu_a(T0, f) is None
    assert pc_pause.declencher(T0, fichier=f) == T0                               # 1er échec : 0 h (relance habituelle)
    assert pc_pause.jusqu_a(T0, f) is None
    fin2 = pc_pause.declencher(T0 + timedelta(hours=2), fichier=f)               # 2e : 6 h
    assert fin2 == T0 + timedelta(hours=8) and pc_pause.jusqu_a(T0 + timedelta(hours=3), f) == fin2
    assert pc_pause.declencher(T0 + timedelta(hours=3), fichier=f) == fin2       # échec pendant la pause : pas d'allongement
    assert pc_pause.declencher(fin2 + timedelta(minutes=1), fichier=f) == fin2 + timedelta(hours=12, minutes=1)    # 3e : 12 h
    assert pc_pause.lever(f) and not f.exists() and not pc_pause.lever(f)
    assert pc_pause.declencher(T0, fichier=f) == T0                               # remis à zéro


def test_daily_en_pause_ne_contacte_pas_youtube():
    config = config_sans_images()
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        f = Path(tmp) / "pause.json"
        pc_pause.declencher(INSTANT - timedelta(hours=1), [6], f)
        o = FauxOutils({v: VTT for v in "abcd"})
        r = pc.lancer("daily", INSTANT, d, config, o, fichier_relance=Path(tmp) / "r.json", fichier_pause=f)
        assert o.appels == [] and r["traitees"] == 0 and r["reporte"] and "pause anti-bot" in r["alertes"][0]
        assert "Pause anti-bot : aucun téléchargement jusqu'au" in (d.data / "runs" / SEM / "_rapport_pc.md").read_text(encoding="utf-8")
        r = pc.lancer("daily", INSTANT, d, config, FauxOutils({v: VTT for v in "abcd"}), fichier_relance=Path(tmp) / "r.json", fichier_pause=f, ignorer_pause=True)
        assert r["traitees"] == 4 and not f.exists()                              # --ignorer-pause : passage normal, succès : pause levée


def test_deuxieme_echec_consecutif_fait_une_pause_sans_relance():
    config = config_sans_images()
    planifiees = []
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        f = Path(tmp) / "pause.json"
        o = FauxOutils({"a": VTT}, erreurs=["b"], erreurs_msg=E429)
        pc.lancer("daily", INSTANT, d, config, o, planifier=lambda q, b: planifiees.append(q), fichier_relance=Path(tmp) / "r.json", fichier_pause=f)
        assert len(planifiees) == 1 and pc_pause.jusqu_a(INSTANT, f) is None      # 1er échec : relance programmée, pas de pause
        plus_tard = INSTANT + timedelta(hours=2)
        o2 = FauxOutils({}, erreurs=["b"], erreurs_msg=E429)
        pc.lancer("daily", plus_tard, d, config, o2, planifier=lambda q, b: planifiees.append(q), fichier_relance=Path(tmp) / "r2.json", relance=True, fichier_pause=f)
        assert len(planifiees) == 1 and pc_pause.jusqu_a(plus_tard, f) == plus_tard + timedelta(hours=6)
        assert "pause anti-bot jusqu'au" in rapport(d)
        assert pc.lancer("daily", plus_tard + timedelta(hours=1), d, config, FauxOutils({}), fichier_pause=f)["reporte"]     # pendant la pause
