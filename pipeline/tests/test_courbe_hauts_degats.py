import coherence_gb
import pytest
from donnees import charger_config

# écrans Results de la semaine du 17/12 : (RC, dégâts)
ECRANS = [(203, 101.17e12), (206, 115.95e12), (209, 136.03e12), (209, 137.91e12), (213, 162.87e12), (221, 237.18e12), (221, 243.58e12)]


@pytest.mark.parametrize("rc,degats", ECRANS)
def test_courbe_suit_les_ecrans_a_hauts_degats(rc, degats):
    config = charger_config()
    lectures = [{"mode": "gb", "score": r, "damage": d, "detail": {}} for r, d in ECRANS]
    lectures += [{"mode": "gb", "score": 196, "damage": 68.77e12, "detail": {}}] * 10
    ordonnee = coherence_gb.calibrer(lectures, config)
    assert abs(rc - coherence_gb.attendu(degats, ordonnee, config)) <= 1.0
