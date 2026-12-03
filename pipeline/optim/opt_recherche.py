"""Exploration guidée (SPEC_OPTIM §4) : équipes, rotation (faisceau puis recuit simulé), timings. Graine fixe : résultats reproductibles."""
import itertools
import math
import random

from opt_moteur import IMAGE, disponible, etat_initial, jouer, relais, simuler

HORIZON = 3.0          # une action n'est candidate que si elle peut partir dans les 3 s


def fin(monde, seq, actif="sjw"):
    return simuler(monde, seq, actif).fin


def seq_de_etat(e):
    """Séquence rejouable [(id ou ("relais", c), attente)] depuis l'état final d'une recherche."""
    return [((("relais", x[1]) if x[0] == "relais" else x[1]), x[2]) for x in e.seq]


def _candidats(monde, e, ordre):
    out = []
    for a in monde.actions.values():
        if a.entree or a.acteur not in ("*", e.actif):
            continue
        t0 = disponible(monde, e, a)
        if t0 is not None and t0 <= e.t + HORIZON:
            out.append(("action", a))
    for c in ordre:
        if c == e.actif or c not in monde.acteurs:
            continue
        out.append(("relais", c))
    if e.entree:
        for a in monde.actions.values():
            if a.entree and a.acteur == e.actif:
                t0 = disponible(monde, e, a)
                if t0 is not None and t0 <= e.t + IMAGE:
                    out.append(("action", a))
    return out


def _score(monde, e):
    if e.fin is not None:
        return e.fin
    reste = e.pv + sum(monde.pv[e.phase + 1:])
    vitesse = e.dmg / e.t if e.t > 0 and e.dmg > 0 else 1e-9
    return e.t + reste / vitesse


def faisceau(monde, actif, largeur, profondeur, ordre=None):
    """Recherche par faisceau sur l'ordre des actions (chacune au plus tôt). Retourne les meilleures séquences [(fin, séquence)]."""
    ordre = ordre or list(monde.acteurs)
    etats = [etat_initial(monde, actif)]
    finis = []
    for _ in range(profondeur):
        suivants = []
        for e in etats:
            for genre, x in _candidats(monde, e, ordre):
                if genre == "relais" and e.seq and e.seq[-1][0] == "relais":
                    continue                              # deux relais de suite = inutile
                f = e.copie()
                if genre == "relais":
                    relais(monde, f, x)
                elif not jouer(monde, f, x):
                    continue
                (finis if f.fin is not None else suivants).append(f)
        if not suivants:
            break
        suivants.sort(key=lambda s: _score(monde, s))
        vus, etats = set(), []
        for s in suivants:
            cle = (round(s.t, 2), s.actif, round(s.pv, 1), s.phase)
            if cle in vus:
                continue
            vus.add(cle)
            etats.append(s)
            if len(etats) >= largeur:
                break
    res = []
    for e in finis + etats:
        seq = seq_de_etat(e)
        res.append((fin(monde, seq, actif), seq))
    res.sort(key=lambda r: r[0])
    out, vus = [], set()
    for f, s in res:
        k = tuple(map(str, s))
        if k not in vus:
            vus.add(k)
            out.append((f, s))
    return out


def recuit(monde, actif, seq, iterations, rng, t0=0.3, t1=0.005):
    """Recuit simulé sur une séquence : échange, déplacement, suppression, insertion. Retourne (meilleure fin, séquence)."""
    ids = list(monde.actions) + [("relais", c) for c in monde.acteurs]
    cur, f_cur = list(seq), fin(monde, seq, actif)
    best, f_best = list(cur), f_cur
    for k in range(iterations):
        T = t0 * (t1 / t0) ** (k / max(1, iterations - 1))
        n = list(cur)
        m = rng.random()
        if m < 0.35 and len(n) > 1:
            i = rng.randrange(len(n) - 1)
            n[i], n[i + 1] = n[i + 1], n[i]
        elif m < 0.6 and len(n) > 1:
            i, j = rng.randrange(len(n)), rng.randrange(len(n))
            n.insert(j, n.pop(i))
        elif m < 0.8 and len(n) > 1:
            n.pop(rng.randrange(len(n)))
        else:
            n.insert(rng.randrange(len(n) + 1), (rng.choice(ids), 0.0))
        f = fin(monde, n, actif)
        if f <= f_cur or rng.random() < math.exp(-(f - f_cur) / T):
            cur, f_cur = n, f
            if f < f_best - 1e-9:
                best, f_best = list(n), f
    return f_best, best


def _est_buff(monde, el):
    ident = el[0]
    if isinstance(ident, tuple):
        return True
    a = monde.actions.get(ident)
    return a is not None and (a.slot in ("support", "ultimate", "remanent") or a.accum > 0 or a.bris >= 6)


def timings(monde, actif, seq, pas=0.1, maxi=2.0):
    """Décalage (attente ≥ 0) de chaque action de buff, une passe de descente par coordonnées. Les décalages négatifs n'existent pas :
    chaque action part déjà au plus tôt (limite écrite dans le rapport)."""
    best, f_best = list(seq), fin(monde, seq, actif)
    for i, el in enumerate(seq):
        if not _est_buff(monde, el):
            continue
        for k in range(1, int(round(maxi / pas)) + 1):
            n = list(best)
            n[i] = (n[i][0], round(k * pas, 3))
            f = fin(monde, n, actif)
            if f < f_best - 1e-9:
                best, f_best = n, f
    return f_best, best


def score_statique(cfg_mode, equipe, infos):
    """Tri des équipes (SPEC §4.1) : buffs de chasseur couvrant le combat + puissance des compétences (Σ mult / recharge)."""
    s = 0.0
    for c in equipe:
        for b in cfg_mode["buffs_chasseurs"].get(c, []):
            d = b.get("duree") or 20
            s += b["valeur"] * min(d, 20) / 20 * 10
        s += sum(a["mult"] / max(a["cd"], 5) for a in infos[c]["actions"].values()) / 10
    return s


def equipes(cfg_mode, infos, maxi):
    out = []
    for eq in itertools.combinations(sorted(infos), 3):
        if not any(sum(a["bris"] for a in infos[c]["actions"].values()) > 0 for c in eq):
            continue                                          # 1 Briseur requis
        out.append((score_statique(cfg_mode, eq, infos), eq))
    out.sort(key=lambda x: (-x[0], x[1]))
    return [list(eq) for _, eq in out[:maxi]]
