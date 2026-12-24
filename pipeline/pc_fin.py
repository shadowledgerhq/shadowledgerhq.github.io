"""v55 (04/12/2026) : fiabiliser la lecture du Results GB quand il n'est visible que dans les dernières secondes de la vidéo.

Cas réels : RaidenShadow pqw3q_sOO9U (175 RC, pipeline : 150 = HUD de fin) et not rimuru play JypGHz1DBZg (188 RC) : l'écran Results
n'apparaît que ~10 s avant la fin et n'est lisible que sur 1 image sur 8 (animation). Trois mesures, sans baisser aucun seuil :
- `fenetre_fin` / `fin_a_lire` : passe DENSE sur les dernières `gb.fin_dense_s` secondes (pas `gb.fin_dense_pas_s`) si aucune lecture
  Results ne couvre la fin de la vidéo ; le vote multi-images est celui de `ocr_ecrans.fusionner_results` (inchangé).
- `rejeter_incoherents` : une lecture d'image dont le RC est incohérent est RETIRÉE du vote (jamais corrigée ni remplacée) : RC < RC du
  HUD, RC hors courbe RC <-> dégâts (coherence_gb), RC tronqué par rapport au RC du titre. Une lecture vérifiée par Alexis n'est
  jamais touchée.
"""
import coherence_gb

DEFAUT = {"actif": True, "fin_dense_s": 12, "fin_dense_pas_s": 0.5, "fin_zones_max": 24, "fin_couverture_s": 1.5, "fin_images_min": 3,
          "tolerance_rejet": 1.5, "balayage": True, "balayage_pas_s": 3}
NOTE_REJET = "RC rejeté du vote ({raison}) : {rc}"


def reglages(config):
    return {**DEFAUT, **((config.get("gb") or {}).get("fiabilite_fin") or {})}


def _est_results(l):
    d = l.get("detail") or {}
    return (l.get("mode") == "gb" and l.get("score_source") in ("debut-fin", "video-complete")
            and d.get("ecran") not in ("combat", "combat_sans_chrono"))


def fenetre_fin(duree_s, config):
    """(début, pas) de la passe dense : les `fin_dense_s` dernières secondes ; None si la durée est inconnue."""
    r = reglages(config)
    if not duree_s or not r["actif"]:
        return None
    return max(0, int(duree_s) - int(r["fin_dense_s"])), r["fin_dense_pas_s"]


def fin_a_lire(lectures, vid, duree_s, config):
    """Vrai si la fin de la vidéo `vid` (GB) n'est pas déjà couverte par un Results lu sur ≥ `fin_images_min` images avec Rage Count."""
    r = reglages(config)
    if not duree_s or not r["actif"]:
        return False
    for l in lectures:
        d = l.get("detail") or {}
        if (l.get("video_id") == vid and _est_results(l) and l.get("score") is not None
                and (d.get("t_fin") or 0) >= duree_s - r["fin_couverture_s"]
                and (d.get("rc_images") or 0) >= r["fin_images_min"]):
            return False
    return True


def balayage_requis(lectures, vid, config):
    """v56 : vrai si AUCUN écran Results GB avec Rage Count n'a été lu pour `vid` (ni par les tris, ni par les fenêtres guidées par le HUD,
    ni par la passe dense de fin) : la vidéo entière est alors balayée à `balayage_pas_s` pour trouver l'écran (WERAD lGiP2VegAQo,
    05/12 : fenêtres 183-213 s et 269-280 s sans résultat, 213-269 s jamais regardé). Lecture seule : la barre de `preuves_gb` ne change pas."""
    r = reglages(config)
    if not r["actif"] or not r["balayage"]:
        return False
    return not any(l.get("video_id") == vid and _est_results(l) and l.get("score") is not None for l in lectures)


def _tronque(rc, titres):
    return any(t > rc and str(t).endswith(str(rc)) for t in titres)


def rejeter_incoherents(nouvelles, existantes, vid, config):
    """Copie de `nouvelles` où le RC d'une lecture d'image de Results est retiré (score None + note) s'il est incohérent ; sinon inchangée."""
    r = reglages(config)
    if not r["actif"]:
        return list(nouvelles)
    autres = [l for l in existantes if l.get("video_id") != vid]
    ordonnee = coherence_gb.calibrer(autres, config)
    cg = coherence_gb.reglages(config)
    titres = {l["score"] for l in existantes if l.get("video_id") == vid and l.get("mode") == "gb" and l.get("score") is not None
              and l.get("score_source") in ("titre", "description")}
    titres |= {(l.get("detail") or {}).get("rc_titre") for l in list(existantes) + list(nouvelles) if l.get("video_id") == vid} - {None}
    huds = [(l.get("detail") or {}).get("hud_rage_count") for l in list(existantes) + list(nouvelles)
            if l.get("video_id") == vid and (l.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")]
    hud = max([h for h in huds if isinstance(h, int)], default=None)
    sortie = []
    for l in nouvelles:
        rc, d = l.get("score"), l.get("detail") or {}
        if l.get("video_id") != vid or not _est_results(l) or not isinstance(rc, int) or d.get("verifie_alexis") or d.get("rc_rejete"):
            sortie.append(l)
            continue
        raison = None
        deg = l.get("damage")
        if hud is not None and rc < hud:
            raison = f"inférieur au RC du HUD {hud}"
        elif ordonnee is not None and rc not in titres and isinstance(deg, (int, float)) and deg >= cg["degats_min"] \
                and abs(rc - coherence_gb.attendu(deg, ordonnee, config)) > coherence_gb.tolerance_pour(deg, config, r["tolerance_rejet"]):
            raison = f"hors courbe dégâts, attendu ≈ {round(coherence_gb.attendu(deg, ordonnee, config))}"
        elif titres and rc not in titres and _tronque(rc, titres):
            raison = "tronqué par rapport au titre"
        if raison is None:
            sortie.append(l)
            continue
        sortie.append({**l, "score": None, "detail": {**d, "rc_rejete": rc},
                       "notes": list(l.get("notes") or []) + [NOTE_REJET.format(raison=raison, rc=rc)]})
    return sortie
