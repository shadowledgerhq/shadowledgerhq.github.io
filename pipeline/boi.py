"""31/12 (Alexis) : mode BOI (Battlefield Of Infinity) ajouté aux classements.

Règles (notice Netmarble 111729 « 12/17 Update Details ») : boss enchaînés contre la montre, récompenses au nombre de boss tués ;
deux modes, Sung Jinwoo et Hunter, donc deux classements (`boi-sjw.json`, `boi-hunter.json`). Classement : round le plus haut, puis
points. Pour l'instant seul le TITRE est lu (aucun écran BOI calibré) : toute ligne reste `a_verifier`. Une vidéo BOI sans round dans
le titre est quand même listée (31/12, Alexis) : `score` 0 dans la lecture, total vide dans le classement, en bas de tableau.

`python3 pipeline/boi.py --semaine 2026-12-24` : reprend les vidéos BOI déjà écartées (`sans_mode` / `pas_de_score`) puis reclasse.
"""
import argparse
import re

MODE = "boi"
SOUS_MODES = ("sjw", "hunter")

_BOI = re.compile(r"(?<![a-z0-9])boi(?![a-z0-9])|batt?le(?:field)? of infinity|\d\s?r\s+infinity|무한의\s?전장|無限の戦場|無限戰場|无限战场", re.I)
_AUTRE = re.compile(r"(?<![a-z0-9])(?:poc|gb|bot|hotm)(?![a-z0-9])|guild boss|power of calamity|battlefield of time|monarchs|"
                    r"권좌|길드|시간의\s?전장|時の戦場", re.I)
_SJW = re.compile(r"(?<![a-z])(?:sjw|jin\s?woo)(?![a-z])|진우|水篠", re.I)
_HUNTER = re.compile(r"(?<![a-z])hunters?\s+(?:mode|dark|light|fire|water|wind|stage)|(?<![a-z])hunters(?![a-z])(?!\s+association)|"
                     r"&\s*hunter|헌터|ハンター|獵人|猎人", re.I)
_ROUNDS = (re.compile(r"(?:(?<![a-z])(?:rounds?|tier|floor)|ラウンド)\s*\.?\s*(\d{1,2}(?:\s*(?:➜|→|-|~)\s*\d{1,2})?)(?![\d/+])", re.I),
           re.compile(r"(?<![\d.,])(\d{1,2})\s*(?:r(?![a-z])|rounds?(?![a-z])|라운드|라(?![가-힣])|階|阶)(?![+])", re.I))
_POINTS_K = re.compile(r"(?<![\d.,])(\d{2,4}(?:\.\d)?)\s?k(?![a-z])", re.I)
_POINTS = re.compile(r"(?<![\d.,])(\d{3},\d{3})(?![\d.,])")


def cite(texte):
    """Le texte parle du BOI."""
    return bool(_BOI.search(texte or ""))


def seul(titre):
    """Vidéo dont le titre ne parle que du BOI (rien à lire pour le PC tant qu'aucun écran BOI n'est calibré)."""
    return cite(titre) and not _AUTRE.search(titre or "")


def texte_boi(titre):
    """Partie du titre qui parle du BOI : tout le titre, ou les seuls segments BOI si un autre mode est aussi cité."""
    titre = titre or ""
    if not cite(titre):
        return ""
    if not _AUTRE.search(titre):
        return titre
    return " / ".join(s for s in re.split(r"\s*[|&+]\s+|\s+/\s+", titre) if cite(s) and not _AUTRE.search(s))


def lire_titre(titre):
    """[{sous_mode, round, points}] d'une vidéo BOI d'après le titre ; [] si le titre ne parle pas du BOI. `round` / `sous_mode` null
    si le titre ne les dit pas."""
    t = texte_boi(titre)
    rounds = [int(n) for motif in _ROUNDS for bloc in motif.findall(t) for n in re.findall(r"\d+", bloc)]
    rounds = [n for n in rounds if 1 <= n <= 99]
    if not t:
        return []
    points = [round(float(x) * 1000) for x in _POINTS_K.findall(t)] + [int(x.replace(",", "")) for x in _POINTS.findall(t)]
    modes = [m for m, motif in zip(SOUS_MODES, (_SJW, _HUNTER)) if motif.search(t)] or [None]
    return [{"sous_mode": m, "round": max(rounds, default=None), "points": max(points) if points else None} for m in modes]


def lectures_titre(meta, lecture_vide):
    """Lectures `_lectures.json` d'une vidéo, d'après son titre."""
    sortie = []
    for x in lire_titre(meta.get("title")):
        lec = lecture_vide(meta, MODE)
        note = f"score provisoire (titre) : round {x['round']}" if x["round"] else "round non écrit dans le titre"
        lec.update(score=x["round"] or 0, score_source="titre", detail={"sous_mode": x["sous_mode"], "points": x["points"]},
                   notes=[note + (f", {x['points']} points" if x["points"] else "")])
        sortie.append(lec)
    return sortie


def cle(lec):
    s = (lec.get("detail") or {}).get("sous_mode")
    return f"{MODE}-{s}" if s in SOUS_MODES else f"{MODE}-inconnu"


def points(x):
    return ((x.get("detail") or {}).get("points") or 0)


def rattraper(d, week, jour):
    """Reprend les vidéos BOI de la semaine sans lecture BOI (écartées, ou sans round dans le titre). Retourne le nombre repris."""
    from tri1 import lecture_vide, remplacer_lectures
    videos, lectures, rejected, processed = d.videos(week), d.lectures(week), d.rejected(week), d.processed()
    motifs = {r["video_id"]: r.get("reason") for r in rejected}
    deja = {x["video_id"] for x in lectures if x["mode"] == MODE}
    reprises = []
    for vid, meta in videos.items():
        if vid in deja or motifs.get(vid) not in (None, "sans_mode", "pas_de_score") or not seul(meta.get("title")):
            continue
        lectures = remplacer_lectures(lectures, vid, lectures_titre(meta, lecture_vide), ("titre",))
        meta["mode_guess"] = [MODE]
        processed[vid].update(status="termine", pc_needed=False, modes=[MODE], updated_at=jour)
        reprises.append(vid)
    d.ecrire(f"rejected/{week}.json", [r for r in rejected if r["video_id"] not in reprises])
    d.ecrire(f"runs/{week}/_videos.json", videos)
    d.ecrire(f"runs/{week}/_lectures.json", lectures)
    d.ecrire("processed.json", processed)
    return len(reprises)


if __name__ == "__main__":
    import classement
    from donnees import Donnees
    from semaine import maintenant
    ap = argparse.ArgumentParser()
    ap.add_argument("--semaine", required=True)
    a = ap.parse_args()
    d = Donnees()
    print(f"{rattraper(d, a.semaine, maintenant().date().isoformat())} vidéo(s) BOI reprise(s)")
    classement.calculer(a.semaine, d)
