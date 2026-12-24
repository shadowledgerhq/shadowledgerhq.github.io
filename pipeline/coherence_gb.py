"""v53 (03/12/2026) : contrôle croisé Rage Count <-> dégâts du Guild Boss.

Relation EMPIRIQUE (à vérifier, aucune source officielle) relevée sur 46 lectures GB des semaines 2026-11-19 à 2026-12-03 :
RC ≈ ordonnee + pente × log10(dégâts), écart maximal 0,8 RC (pente 40,82 : un Rage Count de plus ≈ dégâts × 1,058).
Toutes les erreurs d'OCR connues sortent de la courbe (903 pour 203, 2 pour 193, 7 pour 188, 1 pour 171…).

L'ordonnée est recalée chaque semaine (le boss change) : médiane des écarts des paires (RC, dégâts ≥ 1e11) de la semaine,
seulement si au moins `paires_min` paires tombent à ± `tolerance` de cette médiane ; sinon pas de contrôle (courbe non calibrée).

Usages (jamais de valeur inventée : on choisit parmi des valeurs LUES, on signale le reste) :
- `resoudre_conflit` : RC en conflit de lecture (égalité de votes) -> le seul candidat voté compatible avec les dégâts est gardé
  (Final Score lu, sinon Points du HUD de fin = borne basse) ; la lecture reste `a_verifier`.
- `controler` : RC hors de la courbe -> note ; une lecture `sur` est rétrogradée `a_verifier`.
"""
import math
import statistics

DEFAUT = {"actif": False, "pente": 40.82, "ordonnee": -365.99, "tolerance": 1.5, "paires_min": 3, "degats_min": 1e11,
          "degats_bas": 1.5e13, "tolerance_bas": 8.0}
NOTE_CHOISI = "RC choisi par cohérence avec les dégâts : {rc} (attendu ≈ {att})"
NOTE_INCOHERENT = "RC incohérent avec les dégâts : lu {rc}, attendu ≈ {att}"
NOTE_COHERENT = "RC cohérent avec les dégâts (attendu ≈ {att})"
PREFIXES = ("RC choisi par cohérence", "RC incohérent avec les dégâts", "RC cohérent avec les dégâts")


def reglages(config):
    return {**DEFAUT, **((config.get("gb") or {}).get("coherence_rc") or {})}


def _attendu_brut(degats, r):
    brut = r["ordonnee"] + r["pente"] * math.log10(degats)
    haut = r.get("degats_haut")      # 24/12 (Kalem 213 / 163 T, WERAD 221 / 244 T) : au-delà, la courbe monte plus vite
    if haut and degats > haut:
        brut += (r["pente_haut"] - r["pente"]) * math.log10(degats / haut)
    return brut


def _paire(l, r):
    """(rc, dégâts) d'une lecture GB utilisable pour calibrer, sinon None."""
    d = l.get("detail") or {}
    if l.get("mode") != "gb" or l.get("score") is None or d.get("sans_score") or d.get("ecran") in ("combat", "combat_sans_chrono"):
        return None
    deg = l.get("damage")
    if not isinstance(deg, (int, float)) or deg < r["degats_min"]:
        return None
    return l["score"], deg


def calibrer(lectures, config):
    """Ordonnée de la semaine, ou None si la courbe n'est pas calibrée (trop peu de paires concordantes)."""
    r = reglages(config)
    if not r["actif"]:
        return None
    ecarts = [rc - _attendu_brut(deg, r) for rc, deg in filter(None, (_paire(l, r) for l in lectures))]
    if len(ecarts) < r["paires_min"]:
        return None
    med = statistics.median(ecarts)
    proches = [e for e in ecarts if abs(e - med) <= r["tolerance"]]
    if len(proches) < r["paires_min"]:
        return None
    return r["ordonnee"] + statistics.median(proches)


def tolerance_pour(degats, config, base=None):
    """22/12 (choix d'Alexis) : sous `degats_bas` la courbe log-linéaire n'est pas fiable (23 paires : ±0,3 RC au-dessus de 1,5e13,
    de -7 à +4 en dessous) : tolérance élargie à `tolerance_bas`. Les erreurs d'OCR grossières (1, 4, 7, 194 pour ~141) restent hors tolérance."""
    r = reglages(config)
    t = r["tolerance"] if base is None else base
    return max(t, r["tolerance_bas"]) if degats < r["degats_bas"] else t


def attendu(degats, ordonnee, config):
    r = reglages(config)
    return _attendu_brut(degats, r) - r["ordonnee"] + ordonnee


def _hud_points(lectures, vid):
    """Plus grands Points lus au HUD de combat de la vidéo (borne basse des dégâts de fin), ou None."""
    pts = [(l.get("detail") or {}).get("hud_points") for l in lectures
           if l.get("video_id") == vid and l.get("mode") == "gb" and (l.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")]
    pts = [p for p in pts if isinstance(p, (int, float)) and p > 0]
    return max(pts) if pts else None


def _sans_notes(notes):
    return [n for n in notes if not n.startswith(PREFIXES)]


def resoudre_conflit(l, lectures, ordonnee, config):
    """Lecture GB du Results en conflit de lecture sur le RC (`detail.sans_score`) : si UN SEUL RC voté est compatible avec les
    dégâts (Final Score plausible : à ± tolérance ; Points du HUD seuls : au moins la borne basse), retourne une copie classable
    (`a_verifier`, note), sinon None."""
    r, d = reglages(config), l.get("detail") or {}
    if ordonnee is None or l.get("mode") != "gb" or not d.get("sans_score") or "conflit de lecture : rage_count" not in (l.get("notes") or []):
        return None
    candidats = sorted({v for v, _ in (d.get("votes") or {}).get("rage_count") or [] if isinstance(v, int)})
    if len(candidats) < 2:
        return None
    deg = l.get("damage") if isinstance(l.get("damage"), (int, float)) and l["damage"] >= r["degats_min"] else None
    hud = _hud_points(lectures, l["video_id"])
    if deg is not None:
        att = attendu(deg, ordonnee, config)
        bons = [c for c in candidats if abs(c - att) <= tolerance_pour(deg, config)]
    elif hud is not None:
        att = attendu(hud, ordonnee, config)
        bons = [c for c in candidats if c >= att - r["tolerance"]]
    else:
        return None
    if len(bons) != 1:
        return None
    nd = {k: v for k, v in d.items() if k != "sans_score"}
    nd["rc_attendu"] = round(att, 1)
    notes = [n for n in _sans_notes(l.get("notes") or []) if n != "conflit de lecture : rage_count"]
    notes.append(NOTE_CHOISI.format(rc=bons[0], att=round(att)))
    sortie = {**l, "score": bons[0], "confidence": "a_verifier", "exact": False, "detail": nd, "notes": notes}
    if deg is None:          # Final Score illisible (séparateur perdu…) : dégâts provisoires du HUD, jamais exacts
        nd.update(damage_exact=False, damage_source="hud")
        sortie["damage"] = hud
    return sortie


def controler(l, ordonnee, config):
    """Copie de la lecture GB avec `detail.rc_attendu` et la note de cohérence ; `sur` hors courbe -> `a_verifier`."""
    r, d = reglages(config), l.get("detail") or {}
    if ordonnee is None or l.get("mode") != "gb" or l.get("score") is None or d.get("sans_score"):
        return l
    deg = l.get("damage")
    if not isinstance(deg, (int, float)) or deg < r["degats_min"]:
        return l
    att = attendu(deg, ordonnee, config)
    notes = _sans_notes(l.get("notes") or [])
    choisi = [n for n in (l.get("notes") or []) if n.startswith("RC choisi par cohérence")]
    nd = {**d, "rc_attendu": round(att, 1)}
    if abs(l["score"] - att) <= tolerance_pour(deg, config):
        return {**l, "detail": nd, "notes": notes + (choisi or [NOTE_COHERENT.format(att=round(att))])}
    sortie = {**l, "detail": nd, "notes": notes + [NOTE_INCOHERENT.format(rc=l["score"], att=round(att))]}
    if l.get("confidence") == "sur":
        sortie.update(confidence="a_verifier", exact=False)
    return sortie


def appliquer(lectures, config):
    """Lectures de la semaine -> nouvelle liste : conflits de RC résolus quand c'est possible, puis contrôle de chaque lecture GB."""
    ordonnee = calibrer(lectures, config)
    if ordonnee is None:
        return list(lectures)
    sortie = []
    for l in lectures:
        resolue = resoudre_conflit(l, lectures, ordonnee, config)
        sortie.append(controler(resolue or l, ordonnee, config))
    return sortie
