"""SPEC_ETAPE1 v34 §3 : relecture automatique des vidéos BOT / GB du top 10 provisoire par le PC.

Une vidéo des 10 premières lignes de `bot.json` / `gb.json` (lignes non `sûres`), déjà `termine`, sans écran Results lu (`pc.results_lus`
vide) et lue avec une version des règles du tri 1 plus ancienne que `config.tri1_version`, est remise `en_cours` (`pc_needed`, tris 3 et 4 à
refaire) : le PC la relit avec les règles actuelles. UN SEUL passage par vidéo et par version : `processed[vid].relecture_auto` = version
(pas de boucle si la relecture ne trouve rien). `processed[vid].relecture` = date (jeton : la fusion GitHub / PC garde l'état de la
relecture, `fusion_pc.fusionner_processed`)."""
import json
from pathlib import Path

TOP = 10
MODES = ("bot", "gb")


def candidates(d, week, config, processed):
    """[(video_id, mode)] à relire (sans rien modifier). Ordre : mode, rang dans le fichier."""
    version = config.get("tri1_version") or 0
    sortie, vus = [], set()
    for mode in MODES:
        f = Path(d.data) / "runs" / week / f"{mode}.json"
        try:
            lignes = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for ligne in (lignes if isinstance(lignes, list) else [])[:TOP]:
            if not isinstance(ligne, dict) or ligne.get("confidence") == "sur":
                continue
            for vid in ligne.get("video_ids") or [ligne.get("video_id")]:
                p = processed.get(vid)
                if (vid in vus or not p or p.get("week") != week or p.get("status") != "termine"
                        or (p.get("pc") or {}).get("results_lus") or (p.get("regles") or 0) >= version
                        or p.get("relecture_auto") == version):
                    continue
                vus.add(vid)
                sortie.append((vid, mode))
    return sortie


def poser(d, week, config, processed, jour):
    """Pose la relecture des `candidates` dans `processed` (modifié en place). Retourne [(video_id, mode)]."""
    version = config.get("tri1_version") or 0
    posees = candidates(d, week, config, processed)
    for vid, _ in posees:
        p = processed[vid]
        p.update(status="en_cours", pc_needed=True, relecture=jour, relecture_auto=version, updated_at=jour)
        pc = p.setdefault("pc", {})
        for cle in ("bot_suite", "balayage_bot", "balayage_poc"):
            pc.pop(cle, None)
        pc.update(tri3="a_faire", tri4="a_faire", results_lus=[])
    return posees


def lignes_rapport(posees):
    """Lignes du bloc `_rapport_pc.md` : « Relectures posées (règles) : … » ou rien."""
    if not posees:
        return []
    return ["- Relectures posées (règles plus anciennes, top 10 provisoire sans Results lu) : "
            + ", ".join(f"{vid} ({mode})" for vid, mode in posees)]


VAGUE_RESTE_MAX = 2


def vague_ouverte(v, videos, processed, version):
    """21/12 : `vague` n (défaut 1) d'une relecture manuelle ouverte seulement s'il reste au plus `VAGUE_RESTE_MAX` vidéos encore à lire (ou
    pas encore posées) dans les vagues précédentes de la même semaine : jamais une rafale de téléchargements (anti-bot du 15/12)."""
    n = v.get("vague", 1)
    avant = [processed.get(x["id"]) for x in videos if x.get("semaine") == v.get("semaine") and x.get("vague", 1) < n]
    reste = [p for p in avant if p and ((p.get("relecture_manuelle") or 0) < version
                                       or (p.get("status") == "en_cours" and (p.get("pc") or {}).get("tri4") == "a_faire"))]
    return len(reste) <= VAGUE_RESTE_MAX


def poser_manuelles(d, week, config, processed, jour):
    """v39 §4 / v40 §8 : relectures explicites de `config.relectures_manuelles` pour la semaine `week`, une fois par version. Remet la vidéo
    `en_cours` (`pc_needed`), tris demandés à refaire (`results_lus` vidé) ; `leve_rejet` la sort de `data/rejected` ; `forcer_tri4` et
    `dernier` posent `pc.forcer_tri4` / `relecture_dernier`. Retourne [(video_id, "manuelle")] ; `processed` modifié en place."""
    cfg = config.get("relectures_manuelles") or {}
    version, posees = cfg.get("version", 1), []
    rejetees = None
    for v in cfg.get("videos") or []:
        vid = v["id"]
        p = processed.get(vid)
        version = v.get("version", cfg.get("version", 1))      # 22/12 : une vidéo relue seule, sans relancer toutes les autres
        if p and "version" in v and p.get("relecture") == jour:
            continue                                           # `relecture` (date) est le jeton de fusion : jamais deux fois le même jour
        if not p or v.get("semaine") != week or p.get("week") != week or p.get("relecture_manuelle") == version:
            continue
        if not vague_ouverte(v, cfg["videos"], processed, cfg.get("version", 1)):
            continue
        p.update(status="en_cours", pc_needed=True, relecture=jour, relecture_manuelle=version, updated_at=jour)
        pc = p.setdefault("pc", {})
        pc.pop("rejet", None)
        for cle in ("fin_dense", "balayage", "results_vides", "bot_suite", "balayage_bot", "balayage_poc", "hud_bot"):      # 06/12 (dBlrS78-zmA) : fin dense et balayage refaits avec les règles actuelles
            pc.pop(cle, None)
        pc.update(results_lus=[], palier_suite=[])
        tris = v.get("tris", [3, 4])
        pc["tri3"] = "a_faire" if 3 in tris else "fait"
        pc["tri4"] = "a_faire" if 4 in tris else pc.get("tri4", "a_faire")
        if v.get("fenetres"):
            pc["fenetres"] = v["fenetres"]
        if v.get("forcer_tri4"):
            pc["forcer_tri4"] = True
        if v.get("dernier"):
            p["relecture_dernier"] = True
        if v.get("leve_rejet"):
            if rejetees is None:
                rejetees = d.rejected(week)
            restant = [r for r in rejetees if r.get("video_id") != vid]
            if len(restant) != len(rejetees):
                d.ecrire(f"rejected/{week}.json", restant)
                rejetees = restant
        posees.append((vid, "manuelle"))
    return posees

