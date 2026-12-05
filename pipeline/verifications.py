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
        v = next((x for x in verifs if x["video_id"] == l.get("video_id") and x.get("mode", "gb") == l.get("mode")), None)
        if not v or l.get("score") is None or l["score"] != v["score"] or l.get("confidence") == "sur" and "vérifié par Alexis" in "; ".join(l.get("notes") or []):
            sortie.append(l)
            continue
        d = {k: x for k, x in (l.get("detail") or {}).items() if k != "sans_score"}      # le relevé manuel lève un conflit de lecture (ex. Final Score) : sinon la run « sûre » disparaît du classement
        d["verifie_alexis"] = v["date"]
        l2 = {**l, "confidence": "sur", "exact": False, "detail": d,
              "notes": list(l.get("notes") or []) + [f"vérifié par Alexis ({v['source']}, {v['date']})"]}
        if v.get("final_score") is not None:
            l2["damage"] = v["final_score"]
            d["damage_exact"] = True
        sortie.append(l2)
    return sortie
