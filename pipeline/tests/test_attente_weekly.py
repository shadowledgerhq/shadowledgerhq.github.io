"""05/12 : le weekly planifié du PC (jeudi 01:00) attend le passage GitHub hebdomadaire avant de geler."""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc
from semaine import PARIS, id_semaine, semaine_precedente

INSTANT = datetime(2026, 12, 10, 1, 0, tzinfo=PARIS)
JOUR = "2026-12-10"
WEEK = semaine_precedente(id_semaine(INSTANT))


class D:
    def __init__(self, apres):
        self.n, self.apres = 0, apres

    def meta(self, week):
        assert week == WEEK
        return {"passages": {"weekly": JOUR}} if self.n >= self.apres else {"passages": {"daily": "2026-12-09"}}


class G:
    def __init__(self, d):
        self.d = d

    def tirer(self):
        self.d.n += 1


def test_deja_fait():
    d = D(0)
    assert pc.attendre_weekly_github(d, INSTANT, JOUR, G(d), lambda s: None, lambda m: None) == []


def test_attend_puis_continue():
    d, pauses = D(2), []
    al = pc.attendre_weekly_github(d, INSTANT, JOUR, G(d), pauses.append, lambda m: None)
    assert pauses == [300, 300] and al == ["passage GitHub hebdomadaire attendu 10 min"]


def test_absent_apres_60_min():
    d, pauses = D(99), []
    al = pc.attendre_weekly_github(d, INSTANT, JOUR, G(d), pauses.append, lambda m: None)
    assert len(pauses) == 12 and "absent après 60 min" in al[0]


def test_le_pc_demande_le_passage_github():
    """31/12 : le cron GitHub partait à 04h20 ; le PC demande le passage au lieu d'attendre seulement."""
    d, demandes, ecrits = D(1), [], {}
    d.ecrire = lambda chemin, contenu: ecrits.update({chemin: contenu})
    g = G(d)
    g.pousser = demandes.append
    pc.attendre_weekly_github(d, INSTANT, JOUR, g, lambda s: None, lambda m: None)
    assert ecrits["demandes/weekly.json"]["jour"] == JOUR and len(demandes) == 1
    yml = (Path(__file__).resolve().parents[2] / ".github/workflows/weekly.yml").read_text("utf-8")
    assert "paths: [data/demandes/weekly.json]" in yml
