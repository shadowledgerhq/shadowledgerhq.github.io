"""Moteur de combat de SPEC_OPTIM (v2, §3) : simulateur calibré, intégration exacte entre deux événements.

Le temps des actions est arrondi à l'image (1/30 s) ; entre deux événements (début / fin d'action, fin de buff, fin de Bris, mort d'une
phase), le débit de dégâts est constant et la mort d'une phase est calculée exactement (équivalent au pas de 1/30 s, plus rapide).

Formule (hypothèse, SPEC §3) : dégâts = base × Π groupes (1 + Σ valeurs du groupe), groupes multiplicatifs entre eux ; critique moyen
= 1 + min(1, taux) × dégâts crit. ; Bris = × mult_bris. Variante `formule = "additive"` (Monte Carlo) : 1 + Σ de tous les bonus.
"""
import math

IMAGE = 1 / 30
GROUPES = ("degats", "subis", "penetration", "categorie")       # + critique (taux × dégâts) à part
UNITES_BRIS = {"weak": 1, "medium": 3, "heavy": 6, "almighty": 12}
UNITES_ACCUM = {"weak": 1, "medium": 3, "heavy": 6}


def q(t):
    """Arrondi à l'image supérieure (une action ne commence jamais entre deux images)."""
    return math.ceil(t * 30 - 1e-6) / 30


class Action:
    __slots__ = ("id", "acteur", "slot", "mult", "cd", "anim", "bris", "accum", "cats", "entree", "dispo", "unique", "source")

    def __init__(self, id, acteur, slot, mult=0.0, cd=0.0, anim=1.0, bris=0, accum=0, cats=(), entree=False, dispo=0.0, unique=False, source=""):
        self.id, self.acteur, self.slot, self.mult, self.cd, self.anim = id, acteur, slot, float(mult), float(cd or 0), float(anim)
        self.bris, self.accum, self.cats, self.entree, self.dispo, self.unique, self.source = bris, accum, tuple(cats), entree, float(dispo), unique, source


class Buff:
    """`groupe` : degats | subis | penetration | crit_taux | crit_degats | cat:<categorie> ; `cible` : equipe | porteur ;
    `declencheur` : debut | bris_coup | surcharge | soutien_ou_ultime | relais_sortie | action:<slot> ; `porteur` : id d'acteur ou rôle résolu."""
    __slots__ = ("id", "groupe", "valeur", "duree", "cible", "declencheur", "porteur", "reactivation", "source", "etiquette")

    def __init__(self, id, groupe, valeur, duree=None, cible="equipe", declencheur="debut", porteur=None, reactivation=0.0, source="", etiquette="source"):
        self.id, self.groupe, self.valeur, self.duree, self.cible = id, groupe, float(valeur), duree, cible
        self.declencheur, self.porteur, self.reactivation, self.source, self.etiquette = declencheur, porteur, float(reactivation or 0), source, etiquette


class Monde:
    """Tout ce qui ne change pas pendant un combat : acteurs, actions, buffs, hypothèses, PV des phases."""

    def __init__(self, acteurs, actions, buffs, hyp, pv=None):
        self.acteurs = acteurs            # {id: {"p": échelle de stat, "normale": débit des attaques normales (mult / s)}}
        self.actions = actions            # {id: Action}
        self.buffs = buffs                # [Buff]
        self.hyp = hyp                    # dict d'hypothèses (voir HYP_DEFAUT)
        self.pv = list(pv or [])
        self.par_decl = {}
        for b in buffs:
            self.par_decl.setdefault(b.declencheur.split(":")[0], []).append(b)


HYP_DEFAUT = {"relais": 0.4, "bris_jauge": 25.0, "bris_duree": 8.0, "bris_mult": 1.5, "bris_efficacite": {}, "accum_seuil": 10.0,
              "surcharge_mult": 30.0, "ult_t0": 0.0, "principale_periode": 6.0, "crit_taux": 0.6, "crit_degats": 1.5,
              "penetration_poids": 1.0, "formule": "multiplicative", "zone_atteinte": True, "remise_bris_phase": True}


class Etat:
    __slots__ = ("t", "actif", "cd", "utilise", "buffs", "reactiv", "phase", "pv", "jauge", "brise_fin", "accum", "fin", "phases",
                 "entree", "journal", "dmg", "derniere_principale", "seq")

    def copie(self):
        e = Etat.__new__(Etat)
        e.t, e.actif, e.phase, e.pv, e.jauge, e.brise_fin, e.accum, e.fin = self.t, self.actif, self.phase, self.pv, self.jauge, self.brise_fin, self.accum, self.fin
        e.cd, e.utilise, e.reactiv, e.derniere_principale = dict(self.cd), set(self.utilise), dict(self.reactiv), dict(self.derniere_principale)
        e.buffs, e.phases, e.entree, e.dmg, e.seq = list(self.buffs), list(self.phases), self.entree, self.dmg, list(self.seq)
        e.journal = None if self.journal is None else list(self.journal)
        return e


def etat_initial(monde, actif, journal=False):
    e = Etat()
    e.t, e.actif, e.cd, e.utilise, e.buffs, e.reactiv = 0.0, actif, {}, set(), [], {}
    e.phase, e.pv = 0, (monde.pv[0] if monde.pv else math.inf)
    e.jauge, e.brise_fin, e.accum, e.fin, e.phases, e.entree = monde.hyp["bris_jauge"], -1.0, 0.0, None, [], False
    e.journal, e.dmg, e.derniere_principale, e.seq = ([] if journal else None), 0.0, {}, []
    _declencher(monde, e, "debut", None)
    return e


def _porteur_ok(b, acteur):
    return b.porteur in (None, acteur) or (b.porteur == "*")


def _declencher(monde, e, decl, acteur, slot=None):
    for b in monde.par_decl.get(decl, ()):
        if decl == "action" and b.declencheur != f"action:{slot}":
            continue
        if decl != "debut" and b.porteur not in (None, "*", acteur):
            continue
        if b.groupe == "subis" and b.id.startswith("zone") and not monde.hyp.get("zone_atteinte", True):
            continue
        if e.reactiv.get(b.id, -1.0) > e.t + 1e-9:
            continue
        if b.reactivation:
            e.reactiv[b.id] = e.t + b.reactivation
        fin = math.inf if b.duree is None else e.t + b.duree
        e.buffs = [(x, f) for x, f in e.buffs if x.id != b.id] + [(b, fin)]   # réactivation = durée remise à zéro, pas de cumul


def facteur(monde, e, acteur, cats):
    """Multiplicateur de dégâts à l'instant e.t pour une frappe de `acteur` de catégories `cats`."""
    h = monde.hyp
    g = {"degats": 0.0, "subis": 0.0, "penetration": 0.0, "categorie": 0.0, "crit_taux": h["crit_taux"], "crit_degats": h["crit_degats"]}
    for b, fin in e.buffs:
        if b.cible == "porteur" and b.porteur not in (None, "*", acteur):
            continue
        if b.cible not in ("equipe", "porteur") and b.cible != acteur:      # cible nommée (ex. « sjw »)
            continue
        gr = b.groupe
        if gr.startswith("cat:"):
            if gr[4:] in cats:
                g["categorie"] += b.valeur
        elif gr in g:
            g[gr] += b.valeur
    crit = min(1.0, g["crit_taux"]) * g["crit_degats"]
    pen = g["penetration"] * h["penetration_poids"]
    if h["formule"] == "additive":
        f = 1 + g["degats"] + g["subis"] + pen + g["categorie"] + crit
    else:
        f = (1 + g["degats"]) * (1 + g["subis"]) * (1 + pen) * (1 + g["categorie"]) * (1 + crit)
    if e.brise_fin > e.t + 1e-12:
        f *= h["bris_mult"]
    return f


def _prochaine_frontiere(e, t1):
    b = t1
    for _, fin in e.buffs:
        if e.t + 1e-12 < fin < b:
            b = fin
    if e.t + 1e-12 < e.brise_fin < b:
        b = e.brise_fin
    return b


def _fin_de_phase(monde, e):
    e.phases.append(e.t)
    e.phase += 1
    if e.journal is not None:
        e.journal.append((round(e.t, 4), "phase", e.phase))
    if e.phase >= len(monde.pv):
        e.fin, e.pv = e.t, 0.0
        return
    e.pv = monde.pv[e.phase]
    if monde.hyp.get("remise_bris_phase", True):
        e.jauge, e.brise_fin = monde.hyp["bris_jauge"], -1.0


def avancer(monde, e, t1, debit, acteur, cats):
    """Avance jusqu'à t1 avec un débit de base `debit` (mult × p par seconde) ; s'arrête à la mort de la dernière phase."""
    while e.fin is None and e.t < t1 - 1e-12:
        b = _prochaine_frontiere(e, t1)
        r = debit * facteur(monde, e, acteur, cats) if debit > 0 else 0.0
        if r > 0 and e.pv - r * (b - e.t) <= 1e-9:
            dt = e.pv / r
            e.t += dt
            e.dmg += e.pv
            _fin_de_phase(monde, e)
            continue
        e.pv -= r * (b - e.t)
        e.dmg += r * (b - e.t)
        e.t = b
        e.buffs = [(x, f) for x, f in e.buffs if f > e.t + 1e-12]
        if 0 <= e.brise_fin <= e.t + 1e-12:
            e.brise_fin = -1.0
            e.jauge = monde.hyp["bris_jauge"]


def debit_normal(monde, acteur):
    a = monde.acteurs[acteur]
    return a["normale"] * a["p"]


def disponible(monde, e, a):
    """Instant le plus tôt où l'action `a` peut commencer (hors relais), ou None si impossible."""
    if a.unique and a.id in e.utilise:
        return None
    if a.acteur not in ("*", e.actif):
        return None
    if a.entree and not e.entree:
        return None
    t = max(e.t, e.cd.get(a.id, 0.0), a.dispo)
    if a.slot == "ultimate":
        t = max(t, monde.hyp["ult_t0"])
    if a.slot == "core_attack":
        t = max(t, e.derniere_principale.get(a.acteur, -math.inf) + monde.hyp["principale_periode"])
    return q(t)


def relais(monde, e, vers):
    """Change de chasseur : le relais dure `relais` s sans dégâts ; déclenche les buffs de sortie du chasseur qui part."""
    if vers == e.actif or e.fin is not None:
        return
    _declencher(monde, e, "relais_sortie", e.actif)
    avancer(monde, e, q(e.t) + monde.hyp["relais"], 0.0, e.actif, ())
    e.actif, e.entree = vers, True
    e.seq.append(("relais", vers, 0.0))
    if e.journal is not None:
        e.journal.append((round(e.t, 4), "relais", vers))


def jouer(monde, e, a, attente=0.0, au_plus_tot=None):
    """Joue l'action `a` (relais implicite si un autre chasseur doit la lancer). `au_plus_tot` : instant mesuré (rejeu de la base)."""
    if e.fin is not None:
        return False
    if a.acteur not in ("*", e.actif):
        if au_plus_tot is not None:             # rejeu : le relais finit à l'instant mesuré de l'action
            avancer(monde, e, q(au_plus_tot - monde.hyp["relais"]), debit_normal(monde, e.actif), e.actif, ("normale",))
        relais(monde, e, a.acteur)
    t0 = disponible(monde, e, a)
    if t0 is None:
        return False
    t0 = q(max(t0, e.t + attente, au_plus_tot if au_plus_tot is not None else 0.0))
    avancer(monde, e, t0, debit_normal(monde, e.actif), e.actif, ("normale",))
    if e.fin is not None:
        return True
    if e.journal is not None:
        e.journal.append((round(e.t, 4), "action", a.id))
    e.seq.append(("action", a.id, attente))
    e.entree = False
    e.cd[a.id] = e.t + a.cd
    if a.unique:
        e.utilise.add(a.id)
    if a.slot == "core_attack":
        e.derniere_principale[a.acteur] = e.t
    acteur = e.actif if a.acteur == "*" else a.acteur
    # déclencheurs (au début de l'action)
    _declencher(monde, e, "action", acteur, a.slot)
    if a.slot in ("support", "ultimate"):
        _declencher(monde, e, "soutien_ou_ultime", acteur)
    if a.bris:
        _declencher(monde, e, "bris_coup", acteur)
        if e.brise_fin < e.t:
            e.jauge -= a.bris * (1 + monde.hyp["bris_efficacite"].get(acteur, 0.0))
            if e.jauge <= 0:
                e.brise_fin = e.t + monde.hyp["bris_duree"]
                if e.journal is not None:
                    e.journal.append((round(e.t, 4), "bris", None))
    surcharge = False
    if a.accum:
        e.accum += a.accum
        if e.accum >= monde.hyp["accum_seuil"]:
            e.accum, surcharge = 0.0, True
            _declencher(monde, e, "surcharge", "*")
            if e.journal is not None:
                e.journal.append((round(e.t, 4), "surcharge", None))
    p = monde.acteurs[acteur]["p"] if acteur in monde.acteurs else 1.0
    if surcharge:       # coup de surcharge : instantané, au nom de SJW (hypothèse)
        avancer(monde, e, e.t + IMAGE, monde.hyp["surcharge_mult"] / IMAGE * monde.acteurs.get("sjw", {"p": 1.0})["p"], "sjw", ("surcharge",))
    avancer(monde, e, e.t + a.anim, a.mult * p / a.anim if a.anim > 0 else 0.0, acteur, a.cats)
    return True


def finir_glouton(monde, e, limite=120.0, ordre=None, sans_relais=False, reserve=None):
    """Politique gloutonne jusqu'à la mort du boss (ou `limite`) : meilleure action prête (dégâts / animation), sinon relais, sinon
    attaques normales. `reserve` : {action: instant} actions gardées pour un instant mesuré (pas lancées si leur recharge le chevauche)."""
    ordre = ordre or list(monde.acteurs)
    garde = 0
    while e.fin is None and e.t < limite - 1e-6 and garde < 2000:
        garde += 1
        meilleur, m_t = None, None
        for a in monde.actions.values():
            if a.acteur not in ("*", e.actif) or (a.entree and not e.entree):
                continue
            t0 = disponible(monde, e, a)
            if t0 is None or t0 > e.t + IMAGE * 1.5 or t0 + a.anim > limite:
                continue
            if reserve and a.id in reserve and t0 + a.cd > reserve[a.id] - 1e-6:
                continue
            v = a.mult * (monde.acteurs.get(a.acteur, {"p": 1.0})["p"] if a.acteur != "*" else 1.0) / max(a.anim, 0.2)
            if meilleur is None or v > m_t:
                meilleur, m_t = a, v
        if meilleur is not None and m_t > debit_normal(monde, e.actif):
            jouer(monde, e, meilleur)
            continue
        # un autre chasseur a-t-il une compétence prête ?
        autre = None
        for c in ordre:
            if c == e.actif or c not in monde.acteurs:
                continue
            if any(a.acteur == c and a.slot in ("skill_1", "skill_2", "ultimate", "support", "qte") and e.cd.get(a.id, 0) <= e.t and not (a.slot == "ultimate" and e.t < monde.hyp["ult_t0"])
                   for a in monde.actions.values()):
                autre = c
                break
        if autre is not None and not sans_relais and e.t >= e.cd.get(("relais", e.actif), 0):
            e.cd[("relais", e.actif)] = e.t + 1.0           # pas de ping-pong : 1 s minimum sur un chasseur
            relais(monde, e, autre)
            for a in monde.actions.values():            # compétence d'entrée si prête
                if a.acteur == autre and a.entree and disponible(monde, e, a) is not None and disponible(monde, e, a) <= e.t + IMAGE:
                    jouer(monde, e, a)
                    break
            continue
        prochains = [disponible(monde, e, a) for a in monde.actions.values() if a.acteur in ("*", e.actif) and not a.entree]
        prochains = [x for x in prochains if x is not None and x > e.t + 1e-6]
        cible = min(prochains + [e.t + 1.0, limite])
        avancer(monde, e, cible, debit_normal(monde, e.actif), e.actif, ("normale",))
    if e.fin is None and limite >= 120.0:
        e.fin = math.inf
    return e


def simuler(monde, sequence, actif, finir=True, journal=False, au_plus_tot=False, completer=False):
    """Joue `sequence` = [(id d'action ou ("relais", acteur), attente, instant mesuré ou None)], puis finit en glouton. Retourne l'état.
    `au_plus_tot` : rejeu aux instants mesurés ; `completer` : entre deux instants mesurés, le chasseur actif lance aussi ses compétences
    prêtes non relevées (hypothèse : le relevé du HUD n'a pas tout vu), sans relais."""
    e = etat_initial(monde, actif, journal)
    for i, el in enumerate(sequence):
        ident, attente = el[0], el[1]
        t_mes = el[2] if (au_plus_tot and len(el) > 2) else None
        if completer and t_mes is not None and e.fin is None:
            reserve = {}
            for x in sequence[i:]:
                if not isinstance(x[0], tuple):
                    reserve.setdefault(x[0], x[2])
            besoin_relais = isinstance(ident, tuple) or (ident in monde.actions and monde.actions[ident].acteur not in ("*", e.actif))
            finir_glouton(monde, e, limite=t_mes - (monde.hyp["relais"] if besoin_relais and not isinstance(ident, tuple) else 0.0),
                          sans_relais=True, reserve=reserve)
        if isinstance(ident, tuple) and ident[0] == "relais":
            if t_mes is not None:
                avancer(monde, e, q(t_mes), debit_normal(monde, e.actif), e.actif, ("normale",))
            relais(monde, e, ident[1])
        elif ident in monde.actions:
            jouer(monde, e, monde.actions[ident], attente, t_mes)
        if e.fin is not None:
            break
    if completer and e.fin is None:             # après le dernier instant mesuré : même hypothèse (chasseur actif, sans relais)
        finir_glouton(monde, e, limite=60.0, sans_relais=True)
    if finir:
        finir_glouton(monde, e)
    return e
