"""Point 9 du contrôle quotidien (docs/controle/README.md) : réseau des 3 PC. Lecture seule, sans réseau, sans jeton.
Sources : docs/etat_pc.md (workflow État des PC), data/pcs/*.json, data/runs/<semaine>/, data/processed.json.
Usage : python3 pipeline/controle_reseau.py   -> imprime « VERDICT: OK|ALERTE », puis les lignes du rapport et « A_FAIRE: … » (Alexis)."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from semaine import PARIS

R = Path(__file__).resolve().parents[1]
PCS = ["pc-perso", "pc-lycee", "pc-boulot"]


def lire(p, defaut=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaut


def main():
    lignes, faire, alertes = [], [], []
    etat = (R / "docs" / "etat_pc.md")
    texte = etat.read_text(encoding="utf-8") if etat.exists() else ""
    if not texte:
        alertes.append("docs/etat_pc.md absent (workflow « État des PC » jamais lancé)")
    if "À corriger" in texte and "**Muet**" not in texte:      # les PC muets sont signalés ci-dessous, avec la commande
        alertes.append(re.search(r"\*\*À corriger :\*\* (.+)", texte).group(1)[:200])
    lignes.append("Page d'état : " + (re.search(r"\*\*(.+?)\*\*", texte).group(1) if texte else "absente"))
    # blocs par PC
    for nom in PCS:
        n = lire(R / "data" / "pcs" / f"{nom}.json")
        bloc = re.search(rf"## {nom.replace('pc-', 'pc ').replace('lycee', 'lycée')} .*?(?=\n## |\Z)", texte, re.S)
        act = re.search(r"Dernière activité : (.+)", bloc.group(0)).group(1) if bloc and "Dernière activité" in bloc.group(0) else "jamais vu"
        if n:
            t = datetime.fromisoformat(n["passage"].replace("Z", "+00:00"))
            ps = f"passage {t.astimezone(PARIS).strftime('%d/%m %H:%M')} (Paris), {n.get('traitees', 0)} vidéo(s), poussé"
            errs = [a for a in n.get("alertes") or [] if re.search(r"yt-dlp|ffmpeg|tesseract|anti-bot|429|git|erreur|introuvable", a, re.I) and not a.startswith("régime prudent") and "réussie" not in a]   # 23/12 : info, pas un échec
            if errs:
                alertes.append(f"{nom} : {errs[0][:90]}")
        else:
            ps = "aucun passage poussé"
        lignes.append(f"{nom} : activité {act} (Paris) ; {ps}")
        if bloc and "**Muet**" in bloc.group(0):       # 05/12 : PC muet = passage attendu sans signe (voir pipeline/pc_horaires.py)
            m = re.search(r"\*\*Muet\*\* : (.+)", bloc.group(0))
            alertes.append(f"{nom} MUET : {m.group(1)}")
            faire.append(f"{nom} : vérifier qu'il est allumé et hors veille, puis double-clic sur outils-pc\\0_demarrer.bat (ensuite 8_verifier_taches.bat et 4_journal.bat)")
    if "Jamais vu" in texte:
        faire.append("Lancer outils-pc\\0_demarrer.bat sur le PC jamais vu")
    bl = re.search(r"Verrous bloqués \(PC éteint en route\) : (\d+)", texte)
    if bl and int(bl.group(1)):
        alertes.append(f"{bl.group(1)} verrou(s) bloqué(s) (se libèrent seuls)")
    # classements + en_cours de la semaine en cours
    sem = sorted(p.name for p in (R / "data" / "runs").iterdir() if p.is_dir() and re.match(r"\d{4}-", p.name))[-1]
    manque = [m_ for m_ in ("poc", "bot", "gb") if not (R / "data" / "runs" / sem / f"{m_}.json").exists()]
    proc = lire(R / "data" / "processed.json", {})
    nb = sum(1 for v in proc.values() if v.get("week") == sem and v.get("status") == "en_cours")
    lignes.append(f"Semaine {sem} : classements absents = {', '.join(manque) or 'aucun'} ; vidéos en_cours = {nb}")
    if manque:
        alertes.append("classement(s) absent(s) : " + ", ".join(manque) + " (normal si aucune ligne sûre)")
    print("VERDICT:", "ALERTE" if alertes else "OK")
    for l in lignes:
        print("-", l)
    for a in alertes:
        print("ALERTE:", a)
    for f in faire:
        print("A_FAIRE:", f)


if __name__ == "__main__":
    main()
