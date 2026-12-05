"""05/12 : « DARGO_Dark_102.88T_sololeveling » (WERAD) non découvert : ni « guild boss » ni « arise ». Mot de mode « dargo », « sololeveling » collé."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pc_rejets  # noqa: E402
from donnees import charger_config  # noqa: E402
from youtube import deviner_modes  # noqa: E402

CONFIG = charger_config()
WERAD = "DARGO_Dark_102.88T_sololeveling"
ANTARES = "🔥 JEFE DE GREMIO DARGO: 185 IRAS con EQUIPO DE OSCURIDAD 🌑 | Solo Leveling Arise"


def test_titres_werad_et_antares_gb():
    assert deviner_modes(WERAD, CONFIG) == {"gb"}
    assert deviner_modes(ANTARES, CONFIG) == {"gb"}


def test_pas_de_faux_mode():
    for t in ("Dargo", "boss dargo BOT run 95s Battlefield of Time"):
        assert "poc" not in deviner_modes(t, CONFIG)
    assert deviner_modes("Power of Calamity 5T", CONFIG) == {"poc"}
    assert deviner_modes("Battlefield of Time 90s", CONFIG) == {"bot"}
    assert deviner_modes("Dargoon 12GB phone", CONFIG) == set()


def test_prefiltre_garde_werad():
    m = {"video_id": "v", "title": WERAD, "mode_guess": []}
    e = {"channel_id": "UCX", "status": "en_cours", "pc_needed": True, "pc": {"tri2": "fait"}}
    assert not pc_rejets.sans_mode("v", m, e, [], CONFIG)


def test_requete_et_sla_mots():
    assert "sololeveling dargo" in CONFIG["queries"]["gb"]
    assert "sololeveling" in CONFIG["sla_mots"]
