"""Rattrapage de la découverte hors créneau + alerte muette (11/12)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alerte_decouverte
import etape1
from semaine import parse_iso

CONF = {"rattrapage_heures": 5}


def test_rattrapage_apres_5h():
    now = parse_iso("2026-12-11T08:00:00Z")
    assert etape1.rattrapage_du({}, CONF, now)
    assert etape1.rattrapage_du({"derniere_decouverte": "2026-12-11T02:00:00Z"}, CONF, now)
    assert not etape1.rattrapage_du({"derniere_decouverte": "2026-12-11T04:00:00Z"}, CONF, now)


def test_pas_de_rattrapage_gele_ou_desactive_ou_fenetre_weekly():
    now = parse_iso("2026-12-11T08:00:00Z")
    assert not etape1.rattrapage_du({"frozen": True}, CONF, now)
    assert not etape1.rattrapage_du({}, {}, now)
    jeudi_nuit = parse_iso("2026-12-10T01:30:00Z")     # jeudi 02:30 Paris
    assert not etape1.rattrapage_du({}, CONF, jeudi_nuit)


def test_alerte_muette(tmp_path):
    now = parse_iso("2026-12-11T18:00:00Z")
    assert alerte_decouverte.age_heures(now, tmp_path) is None
    d = tmp_path / "runs" / "2026-12-10"
    d.mkdir(parents=True)
    (d / "_meta.json").write_text(json.dumps({"derniere_decouverte": "2026-12-11T10:00:00Z"}))
    assert round(alerte_decouverte.age_heures(now, tmp_path)) == 8
