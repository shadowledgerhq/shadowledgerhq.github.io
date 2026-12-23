"""24/12 : deux GB de Kalem (« Jefe de gremio 197 irás luz … ») jamais découverts : aucune requête en espagnol."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scores  # noqa: E402
from donnees import charger_config  # noqa: E402
from youtube import deviner_modes  # noqa: E402

CONFIG = charger_config()
TITRE = "Jefe de gremio 197 irás luz Solo Leveling Arise"


def test_requetes_gb_espagnol_et_portugais():
    assert "jefe de gremio solo leveling arise" in CONFIG["queries"]["gb"]
    assert "chefe de guilda solo leveling arise" in CONFIG["queries"]["gb"]


def test_titre_espagnol_gb_et_rage_count():
    assert deviner_modes(TITRE, CONFIG) == {"gb"}
    libelles = scores.RC_LIBELLES + tuple(CONFIG["rage_count_mots"])
    for titre in (TITRE, "Jefe de gremio 213 irás solo leveling arise"):
        assert scores.rage_counts(titre, libelles)
