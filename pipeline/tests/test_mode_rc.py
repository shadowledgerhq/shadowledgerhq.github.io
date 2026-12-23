"""23/12 : un Rage Count collé dans le titre (WERAD) doit suffire à classer la vidéo en GB."""
import json
from pathlib import Path

import youtube

CONF = json.loads((Path(__file__).resolve().parents[1] / "config" / "etape1.json").read_text(encoding="utf-8"))


def test_rc_seul_donne_gb():
    assert "gb" in youtube.deviner_modes("Ant_Dark_243T_221RC_Optimization", CONF)


def test_rc_sans_nombre_ou_dans_un_mot():
    assert youtube.deviner_modes("RC car 5 rcs 12rcx", CONF) == set()
