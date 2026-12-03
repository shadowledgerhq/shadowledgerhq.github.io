"""Simulateur de combat (SPEC_OPTIM §3) : exécution d'une séquence d'actions, courbe de dégâts, phases, calibration.

Tout est relatif à la run de base : les PV de phase sont *calibrés* (jamais lus), la formule est une forme hypothétique
(groupes additifs à l'intérieur, multiplicatifs entre eux). Les résultats sont des écarts estimés (Δ s), pas des chronos garantis.
Les dégâts d'une action sont répartis uniformément sur sa durée d'animation (courbe continue : calibration exacte)."""
from dataclasses import dataclass
import math

INF = float("inf")
PARAMS_DEFAUT = {
    "attaque": {},            # attaque relative par chasseur (1.0 par défaut) : hypothese
    "facteur_crit": 1.0,      # 1 + taux × dégâts crit. moyen : source slagate (compte max), plage ±10 %
    "mult_bris": 1.5,         # boss en état de Bris : calibre/hypothese (valeur non publiée)
    "bris_max": 100.0,        # jauge de Bris : hypothese
    "bris_duree": 8.0,        # durée de l'état de Bris : hypothese (SPEC §1 bis D)
    "pm_max": 1000.0, "pm_regen": 20.0,       # PM : hypothese tant que non relevé
    "jauge_ult_max": 100.0,
    "echelle_anim": 1.0,      # multiplie les durées d'animation (hypothese, plage 0,5-2 s par action)
    "pauses": [],             # secondes de chrono en pause après chaque phase (cinématique) : fixe
}


@dataclass(frozen=True)
class Action:
    id: str
    hunter: str = "?"
    kind: str = "skill"       # skill | ult | qte | tag | basic
    cd: float = 0.0           # recharge (s)
    anim: float = 1.0         # animation (s) : mesure sinon hypothese
    pm: float = 0.0
    mult: float = 1.0         # dégâts, en multiples de l'Attaque de base
    buffs: tuple = ()         # ((groupe, valeur, durée_s), ...) : même groupe = addition, groupes différents = multiplication
    bris: float = 0.0         # points de jauge de Bris ajoutés
    jauge: float = 0.0        # jauge d'ultime gagnée (ult : coûte jauge_ult_max)


class Etat:
    """État de combat après une suite d'actions (copiable pour la recherche en faisceau)."""
    __slots__ = ("t", "cd", "pm", "t_pm", "jauge", "buffs", "bris", "bris_fin", "segments", "seq")

    def __init__(self, params):
        self.t = 0.0; self.cd = {}; self.pm = params["pm_max"]; self.t_pm = 0.0; self.jauge = 0.0
        self.buffs = []; self.bris = 0.0; self.bris_fin = -1.0; self.segments = []; self.seq = []

    def copie(self):
        e = Etat.__new__(Etat)
        for k in self.__slots__:
            v = getattr(self, k)
            setattr(e, k, list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v)
        return e


def appliquer(etat, a, delai, params):
    """Joue l'action `a` après `delai` s d'attente volontaire ; retourne False si impossible (jauge d'ultime insuffisante)."""
    if a.kind == "ult" and etat.jauge < params["jauge_ult_max"] - 1e-9:
        return False
    deb = max(etat.t + delai, etat.cd.get(a.id, 0.0))
    pm = min(params["pm_max"], etat.pm + params["pm_regen"] * (deb - etat.t_pm))
    if pm < a.pm:
        if params["pm_regen"] <= 0:
            return False
        deb += (a.pm - pm) / params["pm_regen"]
        pm = a.pm
    duree = a.anim * params["echelle_anim"]
    mid = deb + duree / 2
    groupes = {}
    for g, v, fin in etat.buffs:
        if fin > mid:
            groupes[g] = groupes.get(g, 0.0) + v
    f_buff = 1.0
    for v in groupes.values():
        f_buff *= 1.0 + v
    f_bris = params["mult_bris"] if mid < etat.bris_fin else 1.0
    degats = params["attaque"].get(a.hunter, 1.0) * a.mult * params["facteur_crit"] * f_buff * f_bris
    if degats > 0 and duree > 0:
        etat.segments.append((deb, deb + duree, degats))
    for g, v, d in a.buffs:
        etat.buffs.append((g, v, deb + d))
    if a.bris:
        etat.bris += a.bris
        if etat.bris >= params["bris_max"]:
            etat.bris = 0.0
            etat.bris_fin = deb + duree + params["bris_duree"]
    etat.jauge = 0.0 if a.kind == "ult" else min(params["jauge_ult_max"], etat.jauge + a.jauge)
    etat.pm = pm - a.pm; etat.t_pm = deb
    etat.cd[a.id] = deb + a.cd
    etat.t = deb + duree
    etat.seq.append((a.id, round(delai, 3)))
    return True


def executer(seq, actions, params):
    """seq = [(id_action, délai), ...] -> Etat, ou None si la séquence est infaisable."""
    e = Etat(params)
    for aid, delai in seq:
        if aid not in actions or not appliquer(e, actions[aid], delai, params):
            return None
    return e


def temps_phases(segments, hp, pauses=()):
    """Chrono (pause des cinématiques exclue) de la fin de chaque phase ; None pour une phase non finie. Dégâts pendant une pause : perdus.
    Les segments d'une séquence ne se chevauchent pas (une action à la fois)."""
    out, i, pause_cum, fin_pause = [], 0, 0.0, -1.0
    reste = hp[0] if hp else 0.0
    for (d, f, dmg) in sorted(segments):
        if i >= len(hp):
            break
        deb = max(d, fin_pause)
        if deb >= f:
            continue
        taux = dmg / (f - d)
        while i < len(hp):
            dispo = taux * (f - deb)
            if dispo + 1e-12 < reste:
                reste -= dispo
                break
            t_reel = deb + reste / taux
            out.append(t_reel - pause_cum)
            p = pauses[i] if i < len(pauses) else 0.0
            pause_cum += p
            fin_pause = t_reel + p
            i += 1
            if i >= len(hp):
                break
            reste = hp[i]
            deb = max(t_reel, fin_pause)
            if deb >= f:
                break
    return out + [None] * (len(hp) - len(out))


def chrono_total(segments, hp, pauses=()):
    t = temps_phases(segments, hp, pauses)
    return INF if (not t or t[-1] is None) else t[-1]


def calibrer(segments, phases_obs, pauses=()):
    """PV de chaque phase = dégâts de la run de base entre les fins de phase observées (en tenant compte des pauses). Retourne (hp, écart_max_s)."""
    hp, deb_reel, cum = [], 0.0, 0.0
    for i, t in enumerate(phases_obs):
        cum = t + sum(pauses[:i])
        hp.append(_degats(segments, deb_reel, cum))
        deb_reel = cum + (pauses[i] if i < len(pauses) else 0.0)
    rejoue = temps_phases(segments, hp, pauses)
    ecart = max((abs((r if r is not None else INF) - o) for r, o in zip(rejoue, phases_obs)), default=0.0)
    return hp, ecart


def _degats(segments, a, b):
    s = 0.0
    for (d, f, dmg) in segments:
        lo, hi = max(a, d), min(b, f)
        if hi > lo:
            s += dmg * (hi - lo) / (f - d)
    return s
