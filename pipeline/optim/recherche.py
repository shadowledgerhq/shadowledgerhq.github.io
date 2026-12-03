"""Recherche (SPEC_OPTIM §4) : faisceau, recuit simulé, décalages de timing. Graine fixe : résultats reproductibles."""
import math
import random

from .modele import INF, Etat, appliquer, chrono_total, executer


def evaluer(seq, actions, params, hp):
    e = executer(seq, actions, params)
    return INF if e is None else chrono_total(e.segments, hp, params["pauses"])


def faisceau(actions, params, hp, largeur=500, profondeur=14, delais=(0.0,)):
    """Retourne les séquences finissant le combat, triées par chrono. Classement partiel : t + PV restants / cadence max (borne optimiste)."""
    total = sum(hp)
    cadence = max((a.mult * params["facteur_crit"] * max(1.0, params["mult_bris"]) / max(a.anim * params["echelle_anim"], 1e-6) * 3.0 for a in actions.values()), default=1.0)
    front, finis = [Etat(params)], []
    for _ in range(profondeur):
        suivants = []
        for e in front:
            for aid in sorted(actions):
                for dl in delais:
                    n = e.copie()
                    if not appliquer(n, actions[aid], dl, params):
                        continue
                    fait = sum(d for _, _, d in n.segments)
                    if fait >= total - 1e-9:
                        c = chrono_total(n.segments, hp, params["pauses"])
                        if c < INF:
                            finis.append((c, list(n.seq)))
                            continue
                    suivants.append((n.t + max(0.0, total - fait) / cadence, len(suivants), n))
        suivants.sort(key=lambda x: (x[0], x[1]))
        front = [n for _, _, n in suivants[:largeur]]
        if not front:
            break
    finis.sort(key=lambda x: (x[0], x[1]))
    return finis


def recuit(seq, actions, params, hp, graine=1, iterations=2000, t0=0.3):
    """Recuit simulé autour d'une séquence : échange, remplacement, retard ±. Retourne (chrono, séquence)."""
    rng = random.Random(graine)
    ids = sorted(actions)
    cur, best = list(seq), list(seq)
    f_cur = f_best = evaluer(cur, actions, params, hp)
    for k in range(iterations):
        cand = list(cur)
        if not cand:
            break
        i = rng.randrange(len(cand)); op = rng.random()
        if op < 0.35 and len(cand) > 1:
            j = rng.randrange(len(cand)); cand[i], cand[j] = cand[j], cand[i]
        elif op < 0.6:
            cand[i] = (rng.choice(ids), cand[i][1])
        elif op < 0.9:
            cand[i] = (cand[i][0], max(0.0, round(cand[i][1] + rng.choice((-0.3, -0.1, 0.1, 0.3)), 3)))
        elif len(cand) > 1:
            cand.pop(i)
        else:
            cand.append((rng.choice(ids), 0.0))
        f = evaluer(cand, actions, params, hp)
        temp = t0 * (1 - k / iterations) + 1e-9
        if f < f_cur or (f < INF and rng.random() < math.exp(-(f - f_cur) / temp)):
            cur, f_cur = cand, f
            if f < f_best:
                best, f_best = list(cand), f
    return f_best, best


def decalages(seq, actions, params, hp, types=("qte", "tag", "ult", "skill"), amplitude=2.0, pas=0.1):
    """Décale chaque action (délai de −2 à +2 s par pas de 0,1 s, jamais < 0) et garde le meilleur ; descente par coordonnées."""
    seq = list(seq)
    f = evaluer(seq, actions, params, hp)
    for _ in range(2):
        for i, (aid, dl) in enumerate(seq):
            if actions[aid].kind not in types:
                continue
            for k in range(-int(round(amplitude / pas)), int(round(amplitude / pas)) + 1):
                nd = round(max(0.0, dl + k * pas), 3)
                cand = seq[:i] + [(aid, nd)] + seq[i + 1:]
                fc = evaluer(cand, actions, params, hp)
                if fc < f - 1e-9:
                    f, seq = fc, cand
                    dl = nd
    return f, seq
