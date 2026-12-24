"""v54 : surcharge MANUELLE datée (`data/verifications_alexis.json`), jamais automatique.

Une entrée = un score relevé à la main par Alexis sur l'écran Results (captures) : {video_id, mode, score, final_score, source, date}.
Elle ne s'applique qu'à une lecture GB de cette vidéo dont le RC est déjà le même (titre, écran) : elle la passe `sur`, note
« vérifié par Alexis (<source>, <date>) ». Un RC différent n'est jamais écrasé (note d'écart, lecture inchangée)."""
import json
from pathlib import Path

CHEMIN = Path(__file__).resolve().parents[1] / "data" / "verifications_alexis.json"


def charger(chemin=None):
    p = Path(chemin or CHEMIN)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def appliquer(lectures, verifs):
    sortie = []
    for l in lectures:
        siennes = [x for x in verifs if x["video_id"] == l.get("video_id") and x.get("mode", "gb") == l.get("mode")]      # 24/12 : 2 runs = 2 entrées
        v = next((x for x in siennes if x["score"] == l.get("score")), siennes[0] if siennes else None)
        if not v or l.get("score") is None or l["score"] != v["score"] or l.get("confidence") == "sur" and "vérifié par Alexis" in "; ".join(l.get("notes") or []):
            sortie.append(l)
            continue
        d = {k: x for k, x in (l.get("detail") or {}).items() if k != "sans_score"}      # le relevé manuel lève un conflit de lecture (ex. Final Score) : sinon la run « sûre » disparaît du classement
        d["verifie_alexis"] = v["date"]
        if v.get("ligne_validee"):      # 24/12 : ligne validée entière (carte de décision) : élément et nombre de runs ne bloquent plus
            d["ligne_validee"] = True
        l2 = {**l, "confidence": "sur", "exact": False, "detail": d,
              "notes": list(l.get("notes") or []) + [f"vérifié par Alexis ({v['source']}, {v['date']})"]}
        if v.get("team") is not None:          # groupe de la run, quand la validation porte sur les deux
            l2["team"] = v["team"]
        if v.get("final_score") is not None:
            l2["damage"] = v["final_score"]
            d["damage_exact"] = True
        sortie.append(l2)
    return sortie


# --- 10/12 : lignes « à vérifier » relevées sur les images gardées (jamais « sûr ») ------------------------------------------------
CHEMIN_IMAGES = Path(__file__).resolve().parents[1] / "data" / "lectures_images.json"


def charger_images(chemin=None):
    p = Path(chemin or CHEMIN_IMAGES)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def ajouter_images(lectures, entrees, videos=None):
    """Ajoute, pour chaque entrée de `data/lectures_images.json`, une lecture GB `a_verifier` (jamais `sur`, `exact` faux) relevée À LA MAIN
    sur une image gardée (docs/essais/ocr) quand le pipeline n'a pas pu la lire. Une entrée : {video_id, mode, score (RC), final_score,
    damage_exact (bool), team (optionnel), source, date, manque}. Sans effet si la vidéo a déjà une lecture à RC (la lecture du pipeline prime).
    Chaque ligne porte une note « relevé sur image par Claude (source, date) ; manque : … »."""
    sortie = list(lectures)
    for e in entrees:
        if any(l.get("video_id") == e["video_id"] and l.get("score") is not None and l.get("score_source") != "record" for l in lectures):
            continue
        base = next((l for l in lectures if l.get("video_id") == e["video_id"]), {})
        m = (videos or {}).get(e["video_id"]) or {}      # métadonnées de la vidéo (_videos.json) si aucune lecture ne les porte
        base = {**{"channel_id": m.get("channel_id"), "channel_title": m.get("channel_title"), "published_at": m.get("published_at"), "lang": m.get("lang")}, **{k: v for k, v in base.items() if v is not None}}
        if not base.get("published_at"):
            continue                                  # vidéo inconnue de cette semaine : aucune ligne inventée
        sortie.append({
            "video_id": e["video_id"], "channel_id": base.get("channel_id"), "channel_title": base.get("channel_title"),
            "published_at": base.get("published_at"), "lang": base.get("lang"), "mode": e.get("mode", "gb"),
            "regles": base.get("regles"), "bot_season_week": None, "player_ingame": None, "damage": e.get("final_score"),
            "gate": None, "hunter_mode": None, "t": e.get("t"), "stage": e.get("boss"), "team": e.get("team"),
            "score": e["score"], "score_source": "image-claude", "exact": False, "confidence": "a_verifier",
            "detail": {"damage_exact": bool(e.get("damage_exact")), "releve_image": e["date"]},
            "notes": [f"relevé sur image par Claude ({e['source']}, {e['date']}) : à vérifier ; manque : {e.get('manque', 'lecture complète du pipeline')}"],
        })
    return sortie
