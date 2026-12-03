"""SPEC_OPTIM §7 : cas jouet dont on connaît la solution ; calibration ; reproductibilité ; adaptateur de la base."""
import itertools
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
from pipeline.optim import donnees, recherche, robustesse  # noqa: E402
from pipeline.optim.modele import INF, PARAMS_DEFAUT, Action, calibrer, chrono_total, executer, temps_phases  # noqa: E402

A = Action("A", mult=1.0, anim=1.0)
B = Action("B", mult=5.0, anim=1.0, cd=4.0)
C = Action("C", mult=0.0, anim=1.0, cd=100.0, buffs=(("x", 1.0, 6.0),))     # buff +100 % pendant 6 s, ne frappe pas
ACTIONS = {a.id: a for a in (A, B, C)}
P = dict(PARAMS_DEFAUT, pm_regen=1e9)
HP = [8.0, 12.0]


def _brute(n):
    meilleur = (INF, None)
    for k in range(1, n + 1):
        for seq in itertools.product("ABC", repeat=k):
            s = [(x, 0.0) for x in seq]
            e = executer(s, ACTIONS, P)
            if e is None:
                continue
            t = chrono_total(e.segments, HP, P["pauses"])
            if t < meilleur[0] - 1e-9:
                meilleur = (t, s)
    return meilleur


def test_faisceau_retrouve_la_meilleure_rotation_connue():
    t_brut, _ = _brute(7)
    finis = recherche.faisceau(ACTIONS, P, HP, largeur=500, profondeur=7)
    assert abs(finis[0][0] - t_brut) < 1e-9


def test_buff_avant_le_gros_coup_est_gagnant():
    sans = executer([("B", 0), ("A", 0), ("A", 0), ("A", 0)], ACTIONS, P)
    avec = executer([("C", 0), ("B", 0), ("A", 0), ("A", 0), ("A", 0)], ACTIONS, P)
    assert sum(d for _, _, d in avec.segments) > sum(d for _, _, d in sans.segments)


def test_calibration_retrouve_les_temps_de_phase():
    base = [("C", 0.0), ("B", 0.0), ("A", 0.0), ("A", 0.0), ("A", 0.0), ("A", 0.0), ("A", 0.0), ("A", 0.0), ("A", 0.0), ("A", 0.0)]
    e = executer(base, ACTIONS, P)
    obs = [4.2, 9.3]
    hp, ecart = calibrer(e.segments, obs, P["pauses"])
    assert ecart < 1e-9 and len(hp) == 2
    assert all(abs(a - b) < 1e-9 for a, b in zip(temps_phases(e.segments, hp), obs))


def test_pause_de_cinematique_exclue_du_chrono():
    segs = [(0.0, 10.0, 10.0)]                       # 1 dégât par seconde
    sans = temps_phases(segs, [3.0, 3.0], [0.0])
    avec = temps_phases(segs, [3.0, 3.0], [2.0])     # 2 s de pause après la phase 1 : dégâts perdus, chrono non compté
    assert abs(sans[1] - 6.0) < 1e-9 and abs(avec[0] - 3.0) < 1e-9 and abs(avec[1] - 6.0) < 1e-9


def test_variante_meilleure_donne_un_delta_negatif_exact():
    base = [("A", 0.0)] * 20
    e0 = executer(base, ACTIONS, P)
    hp, _ = calibrer(e0.segments, [8.0, 16.0], P["pauses"])
    var = [("C", 0.0), ("B", 0.0)] + [("A", 0.0)] * 18
    e1 = executer(var, ACTIONS, P)
    assert chrono_total(e1.segments, hp) < chrono_total(e0.segments, hp)


def test_graine_fixe_meme_resultat():
    f = [("A", 0.0)] * 6
    r1 = recherche.recuit(f, ACTIONS, P, HP, graine=3, iterations=300)
    r2 = recherche.recuit(f, ACTIONS, P, HP, graine=3, iterations=300)
    assert r1 == r2
    base = [("A", 0.0)] * 20
    e0 = executer(base, ACTIONS, P)
    plages = {"facteur_crit": (0.9, 1.1), "mult_bris": (1.2, 2.0)}
    var = {"v": [("C", 0.0), ("B", 0.0)] + [("A", 0.0)] * 18}
    m1 = robustesse.monte_carlo(ACTIONS, P, plages, base, [8.0, 16.0], var, n=50, graine=5)
    m2 = robustesse.monte_carlo(ACTIONS, P, plages, base, [8.0, 16.0], var, n=50, graine=5)
    assert json.dumps(m1) == json.dumps(m2) and m1["v"]["robuste"] is True


def test_adaptateur_base_et_leviers():
    h = [x for x in json.loads((RACINE / "data/db/hunters.json").read_text(encoding="utf-8")) if x["id"] == "agnes-rivera"][0]
    acts = {a.id: a for a in donnees.actions_chasseur(h)}
    assert acts["agnes-rivera:skill_1"].cd == 8.0 and abs(acts["agnes-rivera:skill_1"].mult - 20.925) < 1e-9
    lv = donnees.leviers()
    assert {l["statut"] for l in lv} <= {"variable", "fixe", "exclu"} and all(l["source"] for l in lv)
