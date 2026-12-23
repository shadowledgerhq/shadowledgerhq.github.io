"""Point 14 du contrôle quotidien : activité par PC sur les dernières 24 h (heures de Paris).
Lecture seule, sans réseau (l'historique git doit être complet : `git fetch --unshallow` si besoin).
Sources : commits `données: <pc> lecture vidéo` (1 par vidéo ; « lue » = touche _lectures.json ou rotations/, « écartée » = seulement rejected/),
historique de data/pcs/<pc>.json (un instantané par passage poussé), blocs `passage-pc` de data/runs/*/_rapport_pc.md (pc perso).
Usage : python3 pipeline/activite_pc.py [--heures 24] [--maintenant ISO]   -> tableau markdown + limites de fiabilité."""
import argparse
import sous_processus  # noqa: F401  (décodage sûr des sorties d'outils, cf. sous_processus.py)
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from semaine import PARIS

R = Path(__file__).resolve().parents[1]
PCS = ["pc-perso", "pc-lycee", "pc-boulot"]
ERR = re.compile(r"yt-dlp|ffmpeg|tesseract|anti-bot|429|git|erreur|introuvable|timed out", re.I)


def git(*a):
    return subprocess.run(["git", "-C", str(R), *a], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def paris(t):
    return t.astimezone(PARIS).strftime("%d/%m %H:%M")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--heures", type=int, default=24)
    ap.add_argument("--maintenant")
    a = ap.parse_args()
    fin = iso(a.maintenant) if a.maintenant else datetime.now(timezone.utc)
    debut = fin - timedelta(hours=a.heures)
    res = {p: dict(passages={}, lues=0, ecartees=0, echecs=[], traitees_json=0) for p in PCS}
    limites = []
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        limites.append("dépôt superficiel (shallow) : historique incomplet, chiffres sous-estimés")
    # 1. vidéos : un commit par vidéo
    lots, cur = [], None
    for ln in git("log", f"--since={debut.isoformat()}", "--format=@@%cI\t%s", "--name-only").splitlines():
        if ln.startswith("@@"):
            d, s = ln[2:].split("\t", 1)
            m = re.match(r"données: (pc-\w+) lecture vidéo", s)
            cur = dict(pc=m.group(1), fichiers=[]) if m and m.group(1) in res else None
            if cur:
                lots.append(cur)
        elif ln.strip() and cur is not None:
            cur["fichiers"].append(ln.strip())
    for c in lots:
        lue = any(f.endswith("_lectures.json") or "/rotations/" in f for f in c["fichiers"])
        res[c["pc"]]["lues" if lue else "ecartees"] += 1
    # 2. instantanés data/pcs/<pc>.json (un par passage poussé, peut manquer si deux passages entre deux pushes)
    for p in PCS:
        for ln in git("log", f"--since={(debut - timedelta(hours=3)).isoformat()}", "--format=%H", "--", f"data/pcs/{p}.json").split():
            try:
                d = json.loads(git("show", f"{ln}:data/pcs/{p}.json"))
                t = iso(d["passage"])
            except (ValueError, KeyError):
                continue
            if not (debut <= t <= fin):
                continue
            res[p]["passages"][t.strftime("%Y%m%d%H%M")] = t
            res[p]["traitees_json"] += d.get("traitees", 0) or 0
            errs = [x for x in d.get("alertes") or [] if ERR.search(x) and not x.startswith("régime prudent") and "réussie" not in x]   # 23/12 : info, pas un échec
            if errs:
                res[p]["echecs"].append(f"{paris(t)} {errs[0][:70]}")
    # 3. blocs du rapport PC (pc perso : un bloc par passage, y compris ceux sans instantané)
    for f in sorted((R / "data" / "runs").glob("*/_rapport_pc.md")):
        for m in re.finditer(r"<!-- passage-pc \S+ (\S+) -->(.*?)(?=<!-- passage-pc|\Z)", f.read_text(encoding="utf-8"), re.S):
            t = iso(m.group(1))
            if not (debut <= t <= fin):
                continue
            k = t.strftime("%Y%m%d%H%M")
            if k not in res["pc-perso"]["passages"]:
                res["pc-perso"]["passages"][k] = t
                n = re.search(r"Vidéos traitées ce passage : (\d+)", m.group(2))
                res["pc-perso"]["traitees_json"] += int(n.group(1)) if n else 0
                if "**Passage complet : non**" in m.group(2):
                    e = re.search(r"Erreurs bloquantes : (.+)", m.group(2))
                    res["pc-perso"]["echecs"].append(f"{paris(t)} {(e.group(1) if e else 'passage incomplet')[:70]}")
    print(f"Activité par PC, {debut.astimezone(PARIS):%d/%m %H:%M} → {fin.astimezone(PARIS):%d/%m %H:%M} (Paris)\n")
    print("| PC | Passages | Vidéos lues | Écartées | Échecs | Dernier passage |\n|---|---|---|---|---|---|")
    for p in PCS:
        r = res[p]
        dern = paris(max(r["passages"].values())) if r["passages"] else "aucun vu"
        print(f"| {p} | {len(r['passages'])} | {r['lues']} | {r['ecartees']} | {len(r['echecs'])} | {dern} |")
        if r["lues"] != r["traitees_json"] and not (p != "pc-perso" and r["traitees_json"] <= r["lues"] + r["ecartees"] and r["traitees_json"] >= r["lues"]):
            limites.append(f"{p} : {r['lues']} vidéo(s) lue(s) par commits vs {r['traitees_json']} annoncée(s) par ses instantanés/rapports")
    for p in PCS:
        for e in res[p]["echecs"][:3]:
            print(f"- échec {p} : {e}")
    limites.append("passages = instantanés poussés (un passage dont l'instantané a été écrasé avant le push n'est pas vu) ; vidéos = commits « lecture vidéo », une vidéo relue deux fois compte deux fois")
    print("\nFiabilité : " + " ; ".join(limites))


main()
