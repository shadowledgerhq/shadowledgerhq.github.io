"""Point 14 du contrôle quotidien : activité par PC sur les dernières 24 h (heures de Paris).
Lecture seule, sans réseau (l'historique git doit être complet : `git fetch --unshallow` si besoin).
Sources : historique de data/pcs/<pc>.json (un instantané par passage poussé) et blocs `passage-pc` de data/runs/*/_rapport_pc.md (les 3 PC
y écrivent : perso à chaque passage, renforts quand un passage est interrompu ; le PC est l'auteur du commit qui ajoute le bloc).
« Lues » = compteur des passages eux-mêmes. « Écartées » = commits `données: <pc> lecture vidéo` qui ne touchent que rejected/ parmi les lectures.
Les commits de lecture ne servent PAS à compter les vidéos (une resynchro après conflit git en refait) : ils signalent un passage non vu.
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


PERDU = timedelta(hours=2)   # aucun passage ne dure autant : une lecture plus tardive vient d'un passage sans instantané


def auteur_bloc(chemin, marqueur):
    """PC qui a ajouté ce bloc : les renforts signent leurs commits de leur nom, le perso non."""
    aut = (git("log", "--reverse", "--format=%an", f"-S{marqueur}", "--", chemin).splitlines() or [""])[0]
    return aut if aut in PCS else "pc-perso"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--heures", type=int, default=24)
    ap.add_argument("--maintenant")
    a = ap.parse_args()
    fin = iso(a.maintenant) if a.maintenant else datetime.now(timezone.utc)
    debut = fin - timedelta(hours=a.heures)
    res = {p: dict(passages={}, lues=0, ecartees=0, echecs=[], non_vus=0) for p in PCS}
    debuts = {p: set() for p in PCS}      # tous les débuts de passage connus, fenêtre comprise ou non
    limites = []
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        limites.append("dépôt superficiel (shallow) : historique incomplet, chiffres sous-estimés")
    avant_fenetre = debut - timedelta(hours=12)
    # 1. instantanés data/pcs/<pc>.json (un par passage poussé, peut manquer si deux passages entre deux pushes)
    for p in PCS:
        for h in git("log", f"--since={avant_fenetre.isoformat()}", "--format=%H", "--", f"data/pcs/{p}.json").split():
            try:
                d = json.loads(git("show", f"{h}:data/pcs/{p}.json"))
                t = iso(d["passage"])
            except (ValueError, KeyError):
                continue
            debuts[p].add(t)
            k = t.strftime("%Y%m%d%H%M")
            if not (debut <= t <= fin) or k in res[p]["passages"]:
                continue
            res[p]["passages"][k] = t
            res[p]["lues"] += d.get("traitees", 0) or 0
            errs = [x for x in d.get("alertes") or [] if ERR.search(x) and not x.startswith("régime prudent") and "réussie" not in x]   # 23/12 : info, pas un échec
            if errs:
                res[p]["echecs"].append(f"{paris(t)} {errs[0][:70]}")
    # 2. blocs du rapport PC : passages sans instantané, rattachés au PC qui les a écrits
    for f in sorted((R / "data" / "runs").glob("*/_rapport_pc.md")):
        rel = f.relative_to(R).as_posix()
        for m in re.finditer(r"(<!-- passage-pc \S+ (\S+) -->)(.*?)(?=<!-- passage-pc|\Z)", f.read_text(encoding="utf-8"), re.S):
            t = iso(m.group(2))
            if not (avant_fenetre <= t <= fin):
                continue
            p = auteur_bloc(rel, m.group(1))
            k = t.strftime("%Y%m%d%H%M")
            debuts[p].add(t)
            if t < debut or k in res[p]["passages"]:
                continue
            res[p]["passages"][k] = t
            n = re.search(r"Vidéos traitées ce passage : (\d+)", m.group(3))
            res[p]["lues"] += int(n.group(1)) if n else 0
            e = re.search(r"Erreurs bloquantes : (.+)", m.group(3))
            if e and e.group(1).strip() != "aucune":
                res[p]["echecs"].append(f"{paris(t)} {e.group(1)[:70]}")
    # 3. commits de lecture : vidéos écartées, et lectures qui ne tombent dans aucun passage connu
    for ln in git("log", f"--since={debut.isoformat()}", f"--until={fin.isoformat()}", "--format=@@%cI\t%s", "--name-only").split("@@")[1:]:
        tete, *fichiers = ln.strip().splitlines()
        d, s = tete.split("\t", 1)
        m = re.match(r"données: (pc-\w+) lecture vidéo", s)
        if not m or m.group(1) not in res:
            continue
        p, t = m.group(1), iso(d)
        dernier = max((x for x in debuts[p] if x <= t), default=None)
        if dernier is None or t - dernier > PERDU:
            res[p]["non_vus"] += 1
        elif dernier < debut:      # passage commencé avant la fenêtre : déjà hors compte
            continue
        if any(f.startswith("data/rejected/") for f in fichiers) and not any(f.endswith("_lectures.json") or "/rotations/" in f for f in fichiers):
            res[p]["ecartees"] += 1
    print(f"Activité par PC, {debut.astimezone(PARIS):%d/%m %H:%M} → {fin.astimezone(PARIS):%d/%m %H:%M} (Paris)\n")
    print("| PC | Passages | Vidéos lues | Écartées | Échecs | Dernier passage |\n|---|---|---|---|---|---|")
    for p in PCS:
        r = res[p]
        dern = paris(max(r["passages"].values())) if r["passages"] else "aucun vu"
        print(f"| {p} | {len(r['passages'])} | {r['lues']} | {r['ecartees']} | {len(r['echecs'])} | {dern} |")
        if r["non_vus"]:
            limites.append(f"{p} : {r['non_vus']} commit(s) de lecture hors de tout passage connu (instantané perdu : passages et vidéos lues sous-estimés)")
    for p in PCS:
        for e in res[p]["echecs"][:3]:
            print(f"- échec {p} : {e}")
    limites.append("passages = instantanés poussés (un passage dont l'instantané a été écrasé avant le push n'est pas vu) ; vidéos lues = compteur de chaque passage, une vidéo relue deux fois compte deux fois")
    print("\nFiabilité : " + " ; ".join(limites))


main()
