"""11/12 (TqxUu0mjH88) : `t` flottant dans `elements_hud_par_t` (clés « 390.0 ») ne doit plus lever `int('390.0')`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc  # noqa: E402


def _hud(vid, t, par_t):
    return {"video_id": vid, "t": t, "detail": {"ecran": "combat", "elements_hud_par_t": par_t}}


def test_hud_elements_suffisants_cles_flottantes():
    ls = [_hud("v", 391, {"383.0": ["wind", None, None], "387.0": ["wind", "wind", None], "50": ["fire"]})]
    assert pc.hud_elements_suffisants(ls, "v", 391, amont_s=30, mini_images=2)
    assert not pc.hud_elements_suffisants(ls, "v", 391, amont_s=30, mini_images=3)


def test_hud_elements_suffisants_t_flottant_sans_par_t():
    ls = [{"video_id": "v", "t": 390.0, "detail": {"ecran": "combat", "elements_hud": ["wind"]}}]
    assert pc.hud_elements_suffisants(ls, "v", 395, amont_s=30, mini_images=1)
