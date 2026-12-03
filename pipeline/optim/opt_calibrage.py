"""Calibration (SPEC_OPTIM §3) : PV de chaque phase réglés pour que le rejeu de la run de base retrouve ses temps de phase."""
import math

from opt_moteur import simuler


def temps_phases(monde, sequence, actif, completer=True):
    e = simuler(monde, sequence, actif, au_plus_tot=True, completer=completer)
    return e.phases, e


def calibrer(monde, sequence, actif, phases_cibles, iterations=60, completer=True):
    """Bissection phase par phase (le temps de fin de la phase k croît avec ses PV). Retourne (pv, écarts par phase en s)."""
    cumul = [sum(phases_cibles[:k + 1]) for k in range(len(phases_cibles))]
    n = len(phases_cibles)
    monde.pv = [math.inf] * n
    pv = []
    for k in range(n):
        bas, haut = 0.0, 1.0
        while True:                                   # borne haute : la phase k ne finit pas avant sa cible
            monde.pv = pv + [haut] + [math.inf] * (n - k - 1)
            ph, _ = temps_phases(monde, sequence, actif, completer)
            if len(ph) <= k or ph[k] >= cumul[k]:
                break
            bas, haut = haut, haut * 2
            if haut > 1e15:
                break
        for _ in range(iterations):
            mil = (bas + haut) / 2
            monde.pv = pv + [mil] + [math.inf] * (n - k - 1)
            ph, _ = temps_phases(monde, sequence, actif, completer)
            if len(ph) > k and ph[k] < cumul[k]:
                bas = mil
            else:
                haut = mil
        pv.append((bas + haut) / 2)
    monde.pv = pv
    ph, e = temps_phases(monde, sequence, actif, completer)
    durees = [b - a for a, b in zip([0.0] + ph[:-1], ph)]
    ecarts = [round(d - c, 4) for d, c in zip(durees, phases_cibles)] + [None] * (n - len(durees))
    return pv, ecarts, e
