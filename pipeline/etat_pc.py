"""Page d'état des 3 PC : docs/etat_pc.md (interne, privée). Lancée par .github/workflows/etat-pc.yml (toutes les 2 h, et à chaque poussée de data/pcs/).
Sources : battements et verrous (branches git `verrou/*`, voir pc_reseau.py) + une note par PC `data/pcs/<nom>.json` (écrite à chaque passage).
Usage : python3 pipeline/etat_pc.py [--sans-reseau]"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc_reseau
from semaine import PARIS

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "docs" / "etat_pc.md"
PCS = [("pc-perso", "pc perso", "principal"), ("pc-lycee", "pc lycée", "renfort"), ("pc-boulot", "pc boulot", "renfort")]
SILENCE_H = 3            # un PC principal muet plus longtemps = à corriger
CATEGORIES = (("yt-dlp", "yt-dlp"), ("ffmpeg", "ffmpeg"), ("tesseract", "tesseract"), ("anti-bot", "YouTube bloque (anti-bot)"),
              ("429", "YouTube bloque (anti-bot)"), ("introuvable", "outil introuvable"), ("git", "GitHub (git)"), ("réseau", "réseau"))


def erreurs(alertes):
    """Lignes d'alerte qui sont de vraies erreurs, classées simplement."""
    sortie = []
    for a in alertes or []:
        bas = a.lower()
        if any(m in bas for m in ("erreur", "introuvable", "anti-bot", "429", "git :", "crash", "interrompu")):
            cat = next((n for k, n in CATEGORIES if k in bas), "autre")
            sortie.append(f"{cat} : {a[:140]}")
    return list(dict.fromkeys(sortie))[:5]


def heure(ts):
    return datetime.fromtimestamp(ts, PARIS).strftime("%d/%m %H:%M")


def duree(sec):
    m = int(sec // 60)
    return f"{m} min" if m < 120 else f"{m // 60} h"


def lire_note(nom):
    f = RACINE / "data" / "pcs" / f"{nom}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def construire(maintenant, battements, verrous, reseau_ok=True):
    """Texte de la page. `battements` {nom: {role, vu}}, `verrous` {vid: {pc, etat, expire}}, `maintenant` = timestamp."""
    problemes, blocs = [], []
    for nom, libelle, role_defaut in PCS:
        b, note = battements.get(nom), lire_note(nom)
        role = (b or {}).get("role") or (note or {}).get("role") or role_defaut
        lignes = [f"## {libelle} ({'principal' if role == 'principal' else 'renfort'})"]
        if not b and not note:
            lignes.append("- Jamais vu : lancer `outils-pc\\0_demarrer.bat` sur ce PC.")
            if role == "principal":
                problemes.append(f"{libelle} : jamais vu (lancer 0_demarrer.bat)")
            blocs.append("\n".join(lignes))
            continue
        if b:
            silence = maintenant - b["vu"]
            lignes.append(f"- Dernière activité : {heure(b['vu'])} (il y a {duree(silence)})")
            if silence > SILENCE_H * 3600:
                if role == "principal":
                    problemes.append(f"{libelle} muet depuis {duree(silence)} (en veille ou éteint ?) : les renforts prennent le relais")
                lignes.append("- " + ("**Muet** : en veille ou éteint ?" if role == "principal" else "Silencieux (normal s'il est éteint)."))
        if note:
            t = datetime.fromisoformat(note["passage"].replace("Z", "+00:00")).timestamp()
            n_ec = note.get('ecartees_sans_mode', 0)
            ecart = f" (+ {n_ec} écartée(s) sans téléchargement)" if n_ec else ""
            lignes.append(f"- Dernier passage terminé : {heure(t)} ; vidéos lues : {note.get('traitees', 0)}{ecart} ; poussé sur GitHub : oui")
            if b and b["vu"] - t > 3.5 * 3600:
                lignes.append("- **Un passage a commencé après, sans rien pousser** (arrêté en route ?).")
                problemes.append(f"{libelle} : un passage a démarré mais n'a rien poussé")
            errs = erreurs(note.get("alertes"))
            if errs:
                lignes.append("- Erreurs du dernier passage :")
                lignes += [f"  - {e}" for e in errs]
                problemes.append(f"{libelle} : {errs[0][:80]}")
            else:
                lignes.append("- Erreurs du dernier passage : aucune")
        else:
            lignes.append("- Aucun passage terminé et poussé pour l'instant.")
        blocs.append("\n".join(lignes))
    jeton = verrous.get("youtube")           # 05/12 : jeton YouTube (pc_reseau.jeton_youtube), pas une vidéo
    verrous = {v: x for v, x in verrous.items() if v != "youtube"}
    if jeton and jeton["expire"] > maintenant:
        jeton_txt = (f"- Jeton YouTube : anti-bot signalé par {jeton.get('pc')}, aucun PC n'appelle YouTube avant {heure(jeton['expire'])}\n"
                     if jeton.get("etat") == "antibot" else f"- Jeton YouTube : {jeton.get('pc')} ({jeton.get('etat')})\n")
    else:
        jeton_txt = "- Jeton YouTube : libre\n"
    bloques = [v for v, x in verrous.items() if x.get("etat") == "en_cours" and maintenant - x["expire"] > 1800]
    verrou_txt = f"- Verrous bloqués (PC éteint en route) : {len(bloques)}" + (f" ({', '.join(bloques[:5])}) : ils se libèrent seuls." if bloques else "")
    actifs = sum(1 for x in verrous.values() if x.get("etat") == "en_cours" and x["expire"] > maintenant)
    if not reseau_ok:
        problemes.append("GitHub injoignable pour lire les battements : état partiel")
    verdict = "**Tout va bien.**" if not problemes else "**À corriger :** " + " ; ".join(problemes)
    return (f"# État des 3 PC (interne)\n\n{verdict}\n\n_Mis à jour le {heure(maintenant)} (Paris). Page automatique : ne pas modifier. Guide : docs/GUIDE_3_PC.md._\n\n"
            + "\n\n".join(blocs) + f"\n\n## Verrous\n- Vidéos en cours de lecture maintenant : {actifs}\n{verrou_txt}\n{jeton_txt}")


def main(argv):
    battements, verrous, ok = {}, {}, True
    if "--sans-reseau" not in argv:
        r = pc_reseau.Reseau(RACINE, "etat")
        ok = r.lire()
        battements, verrous = r.pcs, r.verrous
    texte = construire(time.time(), battements, verrous, ok)
    SORTIE.write_text(texte, encoding="utf-8")
    print(texte.split("\n")[2])


if __name__ == "__main__":
    main(sys.argv[1:])
