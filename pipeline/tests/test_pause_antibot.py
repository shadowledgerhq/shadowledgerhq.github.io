"""v48/v50 : pause anti-bot du PC (pc_pause.py) : plus aucun contact avec YouTube pendant la pause, qui s'allonge à chaque échec consécutif."""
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
    fin2 = pc_pause.declencher(T0 + timedelta(hours=2), fichier=f)               # 2e : 2 h (v50)
    assert fin2 == T0 + timedelta(hours=4) and pc_pause.jusqu_a(T0 + timedelta(hours=3), f) == fin2
    assert pc_pause.declencher(T0 + timedelta(hours=3), fichier=f) == fin2       # échec pendant la pause : pas d'allongement
    assert pc_pause.declencher(fin2 + timedelta(minutes=1), fichier=f) == fin2 + timedelta(hours=6, minutes=1)     # 3e : 6 h
    assert pc_pause.lever(f) and not f.exists() and not pc_pause.lever(f)
    assert pc_pause.declencher(T0, fichier=f) == T0                               # remis à zéro


class OutilsSonde(FauxOutils):
    """FauxOutils + `_lancer` (sonde `yt-dlp -F`) : `formats` = sortie renvoyée, None = refus anti-bot."""
    def __init__(self, textes, formats=None, **k):
        super().__init__(textes, **k)
        self.formats, self.sondes = formats, []

    def _lancer(self, cmd, timeout, env=None):
        self.sondes.append(cmd)
        if self.formats is None:
            raise RuntimeError("yt-dlp code 1 : ERROR: Sign in to confirm you're not a bot")
        return self.formats


FORMATS_OK = "137 mp4 1920x1080 30 | video only\n"


def test_daily_en_pause_sonde_puis_mode_degrade():
    """v50 : pendant la pause, une seule sonde `-F` ; refusée -> mode dégradé : aucun sous-titre ni image, classement quand même."""
    config = config_sans_images()
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        f = Path(tmp) / "pause.json"
        pc_pause.declencher(INSTANT - timedelta(hours=1), [6], f)
        o = OutilsSonde({v: VTT for v in "abcd"})
        r = pc.lancer("daily", INSTANT, d, config, o, fichier_relance=Path(tmp) / "r.json", fichier_pause=f)
        assert len(o.sondes) == 1 and "-F" in o.sondes[0] and o.appels == [] and r["traitees"] == 0
        assert any("mode dégradé" in a for a in r["alertes"]) and f.exists()
        assert pc_pause.lire(f)["echecs"] == 1                                    # la sonde refusée n'allonge pas la pause
        r = pc.lancer("daily", INSTANT, d, config, FauxOutils({v: VTT for v in "abcd"}), fichier_relance=Path(tmp) / "r.json", fichier_pause=f, ignorer_pause=True)
        assert r["traitees"] == 4 and not f.exists()                              # --ignorer-pause : passage normal, succès : pause levée


def test_daily_en_pause_sonde_reussie_leve_la_pause():
    config = config_sans_images()
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        f = Path(tmp) / "pause.json"
        pc_pause.declencher(INSTANT - timedelta(hours=1), [6], f)
        o = OutilsSonde({v: VTT for v in "abcd"}, formats=FORMATS_OK)
        r = pc.lancer("daily", INSTANT, d, config, o, fichier_relance=Path(tmp) / "r.json", fichier_pause=f)
        assert len(o.sondes) == 1 and r["traitees"] == 4 and not f.exists()
        assert any("sonde anti-bot réussie" in a for a in r["alertes"])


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
        assert len(planifiees) == 1 and pc_pause.jusqu_a(plus_tard, f) == plus_tard + timedelta(hours=2)     # v50 : 2e échec = 2 h
        assert "pause anti-bot jusqu'au" in rapport(d)
        o3 = OutilsSonde({})
        r3 = pc.lancer("daily", plus_tard + timedelta(hours=1), d, config, o3, fichier_pause=f)      # pendant la pause : sonde refusée, mode dégradé
        assert o3.appels == [] and len(o3.sondes) == 1 and any("mode dégradé" in a for a in r3["alertes"])


def test_mode_degrade_lit_les_miniatures(monkeypatch):
    """v50 : pendant la pause (sonde refusée), le tri 2 (miniatures i.ytimg.com) passe sur les vidéos en_cours, une seule fois chacune."""
    config = config_sans_images()
    config["pc"]["images"]["actif"] = True
    vues = []

    def fausse_miniature(vid, meta, outils, config, lectures, etat, journal=None, telecharger=None):
        vues.append(vid)
        etat["tri2"] = "fait"
        return lectures
    monkeypatch.setattr(pc, "traiter_miniature", fausse_miniature)
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        f = Path(tmp) / "pause.json"
        pc_pause.declencher(INSTANT - timedelta(hours=1), [6], f)
        r = pc.lancer("daily", INSTANT, d, config, OutilsSonde({}), fichier_relance=Path(tmp) / "r.json", fichier_pause=f)
        assert sorted(vues) == list("abcd") and any("4 miniature(s) lue(s)" in a for a in r["alertes"])
        assert all(p["pc"]["tri2"] == "fait" for p in d.processed().values())
        vues.clear()
        pc.lancer("daily", INSTANT, d, config, OutilsSonde({}), fichier_relance=Path(tmp) / "r.json", fichier_pause=f)
        assert vues == []


def test_v51_sous_titres_desactives_par_le_test():
    config = config_sans_images()
    config["pc"]["sous_titres_actifs"] = False
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        o = FauxOutils({v: VTT for v in "abcd"})
        pc.lancer("daily", INSTANT, d, config, o, fichier_relance=Path(tmp) / "r.json", fichier_pause=Path(tmp) / "p.json")
        assert o.appels == []
