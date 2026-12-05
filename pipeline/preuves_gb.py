"""v54 (04/12/2026) : promotion `a_verifier` -> `sur` d'une lecture GB de l'écran Results par PREUVES CONVERGENTES.

Principe : un faux `sur` est pire qu'un `a_verifier`. On ne promeut donc jamais sur une supposition ni sur une seule source :
chaque cas exige des mesures INDÉPENDANTES qui s'accordent, plus l'absence de toute contradiction. Aucune valeur n'est déduite ou
corrigée : on confirme seulement le Rage Count (RC) déjà lu à l'écran.

Deux cas (les deux exigent la courbe RC <-> dégâts, calibrée sur d'AUTRES vidéos de la semaine, et aucune contradiction) :
- `titre`  : RC du Results (même sur UNE seule image) = RC du titre ou de la description (mesure humaine indépendante de l'OCR).
- `images` : RC identique sur >= 3 images, sans valeur plus haute, ET Final Score identique sur >= 2 images (le Player's Score ou
             un Hunter Rank en conflit n'entre pas dans le RC : ils bloquaient seulement le contrôle de somme).

Jamais promu : RC en conflit de lecture / choisi par la courbe seule, somme GB fausse sans Final Score fiable (v56 : `somme_tolerable`), RC < RC du HUD, écart
titre/écran, vidéo publiée juste après le reset, boss différent, note inconnue (liste blanche `NOTES_ADMISES`).
La promotion garde `exact: false` et `damage_exact: false` (comme v32 : preuve convergente, pas preuve arithmétique).
"""
import coherence_gb

DEFAUT = {"actif": True, "tolerance": 1.0, "images_rc": 3, "images_final": 2, "chaines_min": 3, "somme_ecart_max": 0.02, "titre_degats_tol": 0.01}
NOTE = "promu sûr (preuves convergentes v54) : {preuves}"

# Notes qui n'infirment pas le RC (le reste bloque : jamais de promotion sur une note inconnue).
NOTES_ADMISES = ("contrôle sans Hunter Rank", "lecture fusionnée", "compteur animé", "écart OCR zone/image",
                 "conflit de lecture : player_score", "conflit de lecture : hunter_rank_", "RC cohérent avec les dégâts",
                 "Hunter Rank incohérents ignorés", "boss non contrôlé", "séparateur perdu", "chrono HUD déduit",
                 "groupe 1 d'après le Personal Record", "groupe 2 d'après le Personal Record", "RC discordant écarté")


def reglages(config):
    return {**DEFAUT, **((config.get("gb") or {}).get("preuves") or {})}


def _est_results(l):
    d = l.get("detail") or {}
    return (l.get("mode") == "gb" and l.get("score_source") in ("debut-fin", "video-complete")
            and d.get("ecran") not in ("combat", "combat_sans_chrono") and not d.get("sans_score"))


def _courbe_autres(lectures, vid, config, chaines_min):
    """Ordonnée calibrée SANS la vidéo `vid`, sur >= `chaines_min` chaînes distinctes ; None sinon (pas de preuve de courbe)."""
    autres = [l for l in lectures if l.get("video_id") != vid]
    paires = [l for l in autres if coherence_gb._paire(l, coherence_gb.reglages(config))]
    if len({l.get("channel_id") or l.get("channel_title") or l["video_id"] for l in paires}) < chaines_min:
        return None
    return coherence_gb.calibrer(autres, config)


def _rc_stable(l, images_min):
    """RC voté sur >= `images_min` images ; toute autre valeur lue est plus BASSE (étape d'un compteur animé), jamais plus haute."""
    d = l.get("detail") or {}
    votes = {v: n for v, n in (d.get("votes") or {}).get("rage_count") or []}
    if votes.get(l["score"], 0) < images_min and (d.get("rc_images") or 0) < images_min:
        return False
    return all(v < l["score"] for v in votes if v != l["score"])


def _final_stable(l, images_min):
    d = l.get("detail") or {}
    votes = (d.get("votes") or {}).get("final_score") or []
    return (d.get("final_images") or 0) >= images_min and len({v for v, _ in votes}) == 1


PREFIXE_SOMME = "contrôle GB : somme "


def somme_tolerable(l, r):
    """v56 : la somme Player's Score + 6 Hunter Rank ≠ Final Score ne bloque la promotion du RC que si le Final Score n'est pas fiable.
    Retourne le texte de la preuve, ou None (bloquant). Exige le Final Score identique sur >= `images_final` images, ET soit un écart de
    somme <= `somme_ecart_max` (un chiffre d'un Hunter Rank mal lu, ex. Eden : 0,47 %), soit un Final Score à `titre_degats_tol` près
    des dégâts du titre / de la description (ex. Ahmad1195 : somme +29 %, titre 96,3 T). Le RC n'entre pas dans cette somme."""
    d, final = l.get("detail") or {}, l.get("damage")
    if not isinstance(final, (int, float)) or not _final_stable(l, r["images_final"]):
        return None
    rangs, joueur = d.get("hunter_ranks") or [], d.get("player_score")
    if joueur is not None and len(rangs) == 6 and None not in rangs:
        ecart = abs(joueur + (d.get("successor_score") or 0) + sum(rangs) - final) / final
        if ecart <= r["somme_ecart_max"]:
            return f"Final Score sur {d.get('final_images')} images, somme GB discordante de {ecart * 100:.2f} %"
    for t in d.get("degats_texte") or []:
        if t and abs(final - t) / t <= r["titre_degats_tol"]:
            return f"Final Score sur {d.get('final_images')} images = dégâts du titre/description"
    return None


def preuves(l, ordonnee, config):
    """Liste des preuves (texte) si la lecture peut être promue, sinon []."""
    r, d = reglages(config), l.get("detail") or {}
    rc, final = l.get("score"), l.get("damage")
    if (not _est_results(l) or l.get("confidence") == "sur" or not isinstance(rc, int) or not isinstance(final, (int, float))
            or ordonnee is None or not d.get("play_time")):
        return []
    bloquantes = [n for n in l.get("notes") or [] if not n.startswith(NOTES_ADMISES)]
    somme = [n for n in bloquantes if n.startswith(PREFIXE_SOMME)]
    if len(somme) != len(bloquantes):
        return []                                           # contradiction (titre/écran, HUD, reset, RC choisi…) ou note inconnue
    preuve_somme = None
    if somme:                                               # v56 : somme GB discordante : admise seulement si le Final Score est fiable
        preuve_somme = somme_tolerable(l, r)
        if preuve_somme is None:
            return []
    hud = d.get("hud_rage_count")
    if hud is not None and hud > rc:
        return []                                           # un compteur ne décroît pas
    if abs(rc - coherence_gb.attendu(final, ordonnee, config)) > r["tolerance"] or final < coherence_gb.reglages(config)["degats_min"]:
        return []
    courbe = f"courbe RC/dégâts (attendu ≈ {round(coherence_gb.attendu(final, ordonnee, config))})"
    extra = [preuve_somme] if preuve_somme else []
    if rc in (d.get("rc_texte") or []) and _rc_stable(l, 1):
        return [f"RC {rc} = titre/description", f"RC lu à l'écran ({d.get('rc_images') or 1} image(s))", courbe] + extra
    if _rc_stable(l, r["images_rc"]) and _final_stable(l, r["images_final"]):
        return [f"RC {rc} sur {d.get('rc_images')} images", f"Final Score sur {d.get('final_images')} images", courbe] + extra
    return []


def enrichir_titres(lectures, videos, config):
    """v56 : rattrape les lectures déjà stockées (sans `rc_texte` multi-runs ni `degats_texte`) avec le TITRE des vidéos (`_videos.json`) :
    tous les RC du titre (vidéo de 2 runs : « 206RC … 202RC ») et ses dégâts arrondis. N'ajoute que des valeurs ; copie les lectures."""
    import tri1
    from scores import degats_gb, extraire
    sortie = []
    for l in lectures:
        titre = ((videos or {}).get(l.get("video_id")) or {}).get("title")
        if not titre or not _est_results(l):
            sortie.append(l)
            continue
        r = extraire(titre, "gb", config, "titre")
        rc = set()
        if isinstance(r, dict) and r:
            rc = tri1.rc_candidats_texte({"score": r["valeur"], "notes": ["autres candidats : " + ", ".join(r["autres"])] if r["autres"] else []})
        dg = degats_gb(titre, config)
        d = dict(l.get("detail") or {})
        if rc:
            d["rc_texte"] = sorted(set(d.get("rc_texte") or []) | rc)
        if dg:
            d["degats_texte"] = sorted(set(d.get("degats_texte") or []) | {dg})
        sortie.append({**l, "detail": d})
    return sortie


def appliquer(lectures, config):
    """Nouvelle liste de lectures : les Results GB `a_verifier` aux preuves convergentes passent `sur` (note), les autres inchangées."""
    r = reglages(config)
    if not r["actif"] or not (config.get("gb") or {}).get("coherence_rc", {}).get("actif"):
        return list(lectures)
    sortie = []
    for l in lectures:
        if not _est_results(l) or l.get("confidence") == "sur":
            sortie.append(l)
            continue
        p = preuves(l, _courbe_autres(lectures, l["video_id"], config, r["chaines_min"]), config)
        if not p:
            sortie.append(l)
            continue
        d = {**(l.get("detail") or {}), "damage_exact": False, "promotion": "preuves_v54"}
        sortie.append({**l, "confidence": "sur", "exact": False, "detail": d,
                       "notes": list(l.get("notes") or []) + [NOTE.format(preuves=" + ".join(p))]})
    return sortie
