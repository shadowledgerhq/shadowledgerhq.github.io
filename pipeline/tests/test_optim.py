"""SPEC_OPTIM v2 §7 : cas jouet à 3 phases (formule connue), calibration, graine fixe."""
import json
import math
import random
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline" / "optim"))
import opt_calibrage as calibrage  # noqa: E402
import opt_donnees as donnees  # noqa: E402
import opt_moteur as M  # noqa: E402
import opt_recherche as recherche  # noqa: E402


def jouet(pv=(20, 20, 20)):
    """1 chasseur : A = 10 (recharge 5 s, 1 s), B = buff +100 % 10 s (recharge 30 s, 1 s, 0 dégât), attaques normales 1 / s."""
    acteurs = {"a": {"p": 1.0, "normale": 1.0}}
    actions = {"a:A": M.Action("a:A", "a", "skill_1", 10, 5, 1), "a:B": M.Action("a:B", "a", "skill_2", 0, 30, 1)}
    buffs = [M.Buff("b", "degats", 1.0, 10, declencheur="action:skill_2", porteur="a")]
    hyp = dict(M.HYP_DEFAUT, crit_taux=0, crit_degats=0, bris_jauge=1e9)
    return M.Monde(acteurs, actions, buffs, hyp, pv=list(pv))


def test_formule_exacte_du_jouet():
    # B (0-1 s, buff jusqu'à 10 s) ; A 1-2 s : 10 × 2 = 20 → phase 1 à 2,0 s ; normales ×2 de 2 à 6 s = 8 ; A à 6 s : 12 restants à 20/s → 6,6 s
    e = M.simuler(jouet(), [("a:B", 0), ("a:A", 0)], "a")
    assert [round(x, 6) for x in e.phases[:2]] == [2.0, 6.6]


def test_recherche_retrouve_la_meilleure_rotation():
    import itertools
    m = jouet()
    # meilleure rotation connue : force brute sur toutes les séquences de 1 à 7 actions (puis glouton)
    tout = [(M.simuler(m, [(x, 0) for x in s], "a").fin, s) for n in range(1, 8) for s in itertools.product(("a:A", "a:B"), repeat=n)]
    meilleur, seq_connue = min(tout)
    res = recherche.faisceau(m, "a", 50, 8)
    f, seq = recherche.recuit(m, "a", res[0][1], 300, random.Random(1))
    assert abs(f - meilleur) < 1e-6
    sans_buff = M.simuler(m, [("a:A", 0)], "a").fin
    assert round(f - sans_buff, 6) == round(meilleur - sans_buff, 6)          # Δ exact


def test_calibration_retrouve_les_temps_de_phase():
    m = jouet((math.inf,) * 3)
    seq = [("a:A", 0, 0.0), ("a:B", 0, 2.0), ("a:A", 0, 6.0), ("a:A", 0, 12.0)]
    pv, ecarts, _ = calibrage.calibrer(m, seq, "a", [3.0, 4.0, 5.0], completer=False)
    assert all(abs(x) <= 0.05 for x in ecarts) and all(p > 0 for p in pv)


def test_analyse_des_competences():
    h = {"skills": [{"type": "basic_attack", "effects_text_en": "Stage 1 Damage: 100-200% of the user's Attack Stage 2 Damage: 50-100% of the user's Attack"},
                    {"type": "skill_1", "cooldown": 15.0, "effects_text_en": "Damage: 2688-4032% of the user's Max HP ・Deals medium Break damage"},
                    {"type": "skill_2", "cooldown": 10.0, "effects_text_en": "Damage: 2290-3435% of the user's Attack ・Applies Heavy Elemental Accumulation effect"}]}
    i = donnees.analyser_chasseur(h)
    assert i["normale"] == 3.0 and i["actions"]["skill_1"]["mult"] == 40.32 and i["actions"]["skill_1"]["stat"] == "max_hp"
    assert i["actions"]["skill_1"]["bris"] == 3 and i["actions"]["skill_2"]["accum"] == 6


def test_options_ombres_lues_dans_la_base():
    opts = {o["id"]: o for o in donnees.options_ombres(str(RACINE))}
    assert opts["beste"]["effets"][0]["groupe"] == "penetration"
    assert opts["tusk"]["effets"][0] == {"groupe": "cat:principale", "valeur": 0.6}        # valeur après le patch du 22/10


def test_base_bot_calibree_et_graine_fixe(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("optim_cli", RACINE / "pipeline" / "optim" / "optim.py")
    optim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(optim)
    r1 = optim.lancer(str(RACINE), "bot", tirages=3, sortie=str(tmp_path / "a"), rapide=True)
    assert r1["base"]["acceptee"] and all(abs(x) <= 0.05 for x in r1["base"]["ecarts_phase_s"])
    optim.lancer(str(RACINE), "bot", tirages=3, sortie=str(tmp_path / "b"), rapide=True)
    a = (tmp_path / "a" / "resultats.json").read_text(encoding="utf-8")
    b = (tmp_path / "b" / "resultats.json").read_text(encoding="utf-8")
    assert a == b
    assert (tmp_path / "a" / "_rapport.md").exists() and json.loads(a)["variantes"]


def test_equipe_imposee_et_alerte_de_fidelite(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("optim_cli2", RACINE / "pipeline" / "optim" / "optim.py")
    optim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(optim)
    r = optim.lancer(str(RACINE), "bot", tirages=2, sortie=str(tmp_path), rapide=True)
    imp = [v for v in r["variantes"] if v["imposee"]]
    assert any(sorted(v["equipe"]) == sorted(["son-kihoon", "sian-halat", "thalia-de-rossi"]) and v["delta_median"] is not None for v in imp)
    assert any(v["genre"] == "equipe_relatif" for v in imp)
    rapport = (tmp_path / "_rapport.md").read_text(encoding="utf-8")
    assert ("MODÈLE NON FIDÈLE" in rapport) == (not r["fidelite"]["fidele"])


def test_animations_mesurees_remplacent_le_defaut(tmp_path):
    cfg = json.load(open(RACINE / "pipeline/config/optim.json", encoding="utf-8"))["bot"]
    d = tmp_path / "data" / "rotations" / cfg["semaine_donnees"]
    d.mkdir(parents=True)
    mesures = [{"slot": "skill_1", "anim_s": x} for x in (0.6, 0.8, 0.7)] + [{"slot": "ultimate", "anim_s": 2.0}]
    (d / "_animations_bot.json").write_text(json.dumps({cfg["base"]["video_id"]: {"version": 1, "runs": {"1": mesures}}}))
    assert donnees.animations_mesurees(str(tmp_path), cfg) == {"skill_1": 0.7}     # ultimate : 1 mesure < min_mesures
    assert donnees.animations_mesurees(str(tmp_path), dict(cfg, animations_mesurees={"actif": False})) == {}
