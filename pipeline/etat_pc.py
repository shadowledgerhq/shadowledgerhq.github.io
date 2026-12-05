"""Page d'état des 3 PC : docs/etat_pc.md (interne, privée). Lancée par .github/workflows/etat-pc.yml (toutes les 2 h, et à chaque poussée de data/pcs/).
Sources : battements et verrous (branches git `verrou/*`, voir pc_reseau.py) + une note par PC `data/pcs/<nom>.json` (écrite à chaque passage).
Usage : python3 pipeline/etat_pc.py [--sans-reseau]"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc_horaires
import pc_reseau
from semaine import PARIS

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "docs" / "etat_pc.md"
PCS = [("pc-perso", "pc perso", "principal"), ("pc-lycee", "pc lycée", "renfort"), ("pc-boulot", "pc boulot", "renfort")]
COMMANDE = "sur ce PC (allumé, hors veille) : double-clic sur outils-pc\\0_demarrer.bat, puis outils-pc\\8_verifier_taches.bat et outils-pc\\4_journal.bat"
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


def comptes(note):
    """Une seule ligne de comptes, mêmes mots partout : file vue (vidéos à lire au départ) -> lues (téléchargées et lues), écartées (soldées sans
    téléchargement), prises par un autre PC, laissées (PC en secours). `traitees` de la note = lues. Notes anciennes : seulement les champs présents."""
    morceaux = []
    if note.get("file_vue") is not None:
        morceaux.append(f"file vue au départ {note['file_vue']}")
    morceaux.append(f"lues {note.get('traitees', 0)}")
    for cle, texte in (("ecartees_sans_mode", "écartées sans téléchargement"), ("verrouillees", "prises par un autre PC"), ("laissees", "laissées (PC en secours)")):
        if note.get(cle):
            morceaux.append(f"{texte} {note[cle]}")
    ligne = "Vidéos : " + " ; ".join(morceaux)
    if note.get("raison_zero"):
        ligne += f" — rien lu : {note['raison_zero']}"
    return ligne


def construire(maintenant, battements, verrous, reseau_ok=True, horaires=None, muets=True):
    """Texte de la page. `battements` {nom: {role, vu}}, `verrous` {vid: {pc, etat, expire}}, `maintenant` = timestamp."""
    horaires = pc_horaires.charger() if horaires is None else horaires
    problemes, blocs = [], []
    for nom, libelle, role_defaut in PCS:
        b, note = battements.get(nom), lire_note(nom)
        role = (b or {}).get("role") or (note or {}).get("role") or role_defaut
        lignes = [f"## {libelle} ({'principal' if role == 'principal' else 'renfort'})"]
        if not b and not note and not muets:
            lignes.append("- Battements non lus (mode sans réseau).")
            blocs.append("\n".join(lignes))
            continue
        if not b and not note:
            lignes.append("- Jamais vu : lancer `outils-pc\\0_demarrer.bat` sur ce PC.")
            if role == "principal":
                problemes.append(f"{libelle} : jamais vu (lancer 0_demarrer.bat)")
            blocs.append("\n".join(lignes))
            continue
        if b:
            silence = maintenant - b["vu"]
            lignes.append(f"- Dernière activité : {heure(b['vu'])} (il y a {duree(silence)})")
        regle = horaires.get(nom)
        sign = datetime.fromtimestamp(b["vu"], PARIS) if b else None
        if regle and reseau_ok and muets:       # sans lecture des battements (--sans-reseau, GitHub injoignable) : pas de détection de PC muet
            ratees = pc_horaires.manques(regle, sign, datetime.fromtimestamp(maintenant, PARIS), horaires.get("tolerance_min", 60))
            suivant = pc_horaires.prochain(regle, datetime.fromtimestamp(maintenant, PARIS))
            if suivant:
                lignes.append(f"- Prochain passage attendu : {suivant:%d/%m %H:%M} (Paris)")
            if len(ratees) >= regle.get("creneaux_manques_alerte", 1):
                dern = f"dernier signe {heure(b['vu'])} (Paris)" if b else "aucun signe"
                lignes.append(f"- **Muet** : {len(ratees)} passage(s) attendu(s) sans signe (dernier attendu {ratees[-1]:%d/%m %H:%M}) ; {dern}.")
                lignes.append(f"- À faire {COMMANDE}.")
                problemes.append(f"{libelle} muet : passage de {ratees[-1]:%H:%M} manqué ({dern}) ; {COMMANDE}")
        if note:
            t = datetime.fromisoformat(note["passage"].replace("Z", "+00:00")).timestamp()
            lignes.append(f"- Dernier passage : début {heure(t)}" + (f", fin {heure(datetime.fromisoformat(note['fin'].replace('Z', '+00:00')).timestamp())}" if note.get("fin") else "") + " (Paris) ; poussé sur GitHub : oui")
            lignes.append("- " + comptes(note))
            if b and b["vu"] > t + 1800 and maintenant - b["vu"] > 3.5 * 3600:      # un passage a commencé après la note et ne s'est toujours pas terminé 3 h 30 plus tard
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
    texte = construire(time.time(), battements, verrous, ok, muets="--sans-reseau" not in argv)
    SORTIE.write_text(texte, encoding="utf-8")
    print(texte.split("\n")[2])


if __name__ == "__main__":
    main(sys.argv[1:])
