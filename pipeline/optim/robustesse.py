"""Robustesse (SPEC_OPTIM §5) : Monte Carlo sur les hypothèses, recalibration à chaque tirage, Δ de chaque variante."""
import random

from .modele import INF, calibrer, chrono_total, executer


def tirer_params(params, plages, rng):
    p = dict(params)
    for cle, (lo, hi) in plages.items():
        p[cle] = rng.uniform(lo, hi)
    return p


def _quantile(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def monte_carlo(actions, params, plages, base_seq, phases_obs, variantes, n=500, graine=7, seuil=0.95):
    """variantes = {nom: [(id, délai), ...]} ; retourne {nom: {delta_median, p5, p95, part_meilleure, robuste, tirages}}."""
    rng = random.Random(graine)
    deltas = {k: [] for k in variantes}
    for _ in range(n):
        p = tirer_params(params, plages, rng)
        e0 = executer(base_seq, actions, p)
        if e0 is None:
            continue
        hp, ecart = calibrer(e0.segments, phases_obs, p["pauses"])
        t0 = chrono_total(e0.segments, hp, p["pauses"])
        for nom, seq in variantes.items():
            e = executer(seq, actions, p)
            t = INF if e is None else chrono_total(e.segments, hp, p["pauses"])
            deltas[nom].append(t - t0)
    out = {}
    for nom, d in deltas.items():
        fin = [x for x in d if x < INF]
        part = sum(1 for x in d if x < -1e-9) / len(d) if d else 0.0
        out[nom] = {"delta_median": _quantile(fin, 0.5) if fin else None, "p5": _quantile(fin, 0.05) if fin else None,
                    "p95": _quantile(fin, 0.95) if fin else None, "part_meilleure": round(part, 3), "robuste": bool(d) and part >= seuil, "tirages": len(d)}
    return out
