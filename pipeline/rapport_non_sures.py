"""22/12 : liste des vidéos NON SÛRES d'une semaine (GB, POC, BOT) avec la cause de chacune et, surtout, si on peut la REJOUER hors ligne.

    python3 pipeline/rapport_non_sures.py [AAAA-MM-JJ] [--ecrire]

Sans argument : dernière semaine de `data/runs/`. Lecture seule (aucun appel YouTube). `--ecrire` : `docs/controle/non-sures-<semaine>.md`
(lu par le contrôle de 08h30) et `data/non_sures/<semaine>.json` (historique pour comparer d'un jour à l'autre).

Chaque vidéo reçoit un statut :
- `rejouable` : des écrans Results/RESULT/palier sont archivés (`docs/essais/ocr`) -> `relire_images.py --mode <mode> --non-sures` peut les relire ;
- `images_absentes` : aucune image archivée -> seul un PC (YouTube) peut la relire ; si l'écran n'a jamais été vu, c'est un défaut de recherche ;
- `regle` : l'écran est lu, c'est une règle (élément, semaine, boss) qui la garde non sûre : pas un défaut de lecture.
Une cause jamais vue (aucun motif connu) est classée `inconnue` : c'est LE signal « cause nouvelle » que le contrôle doit traiter.
La barre « sûr » n'est jamais touchée ici."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
OCR = RACINE / "docs" / "essais" / "ocr"
MODES = ("gb", "poc", "bot")
SUFFIXE_IMAGE = {"gb": "*.jpg", "poc": "*_poc_palier.jpg", "bot": "*_bot.jpg"}

CAUSES = [      # (code, libellé, motif sur les notes ; `regle` = pas un défaut de lecture)
    ("temps_jeu_non_lu", "BOT : temps de jeu (haut droite) non lu", r"temps de jeu non lu", False),
    ("temps_jeu_ecart", "BOT : temps de jeu ≠ dernière phase (arrondi du jeu ou mauvaise lecture)", r"temps de jeu \d+ ≠", False),
    ("ecran_illisible", "écran vu mais phases/chrono/Play Time non lus ensemble", r"écran BOT illisible", False),
    ("chrono_incomplet", "BOT : chrono incomplet (phases manquantes)", r"chrono incomplet", False),
    ("instable", "même temps lu sur une seule image / lectures différentes", r"temps instable|lu sur une seule image", False),
    ("titre_seul", "score du titre/description seulement : écran jamais lu", r"score provisoire \((titre|description|miniature)\)|palier (et % )?du titre", False),
    ("final_illisible", "GB : Final Score illisible ou tronqué", r"Final Score (illisible|implausible|lu tronqué)|dégâts (run \d )?inconnus", False),
    ("somme_gb", "GB : somme Player's Score + Hunter Rank ≠ Final Score", r"contrôle GB : somme", False),
    ("conflit_lecture", "GB : conflit de lecture entre images (champ à relire)", r"conflit de lecture", False),
    ("rc_degats", "GB : courbe RC/dégâts", r"écart improbable", False),
    ("autre_run", "GB : l'autre run du joueur n'est pas confirmée", r"autre run|run provisoire", False),
    ("deux_runs", "GB : 2 runs annoncées, 1 seule comptée (élément d'une run non lu)", r"2 runs annoncées", False),
    ("element", "règle d'élément de la semaine", r"élément", True),
    ("semaine", "semaine douteuse (écran ou titre d'une autre semaine)", r"semaine", True),
    ("boss", "boss différent / non contrôlé en conflit", r"boss différent", True),
    ("autre_mode", "mode douteux", r"autre mode", True),
]


def cause_de(notes):
    """(code, libellé, regle) de la première cause connue dans `notes`, sinon (`inconnue`, notes, False)."""
    texte = " ; ".join(notes or [])
    for code, libelle, motif, regle in CAUSES:
        if re.search(motif, texte, re.IGNORECASE):
            return code, libelle, regle
    return "inconnue", texte or "aucune note", False


def ecran_absent(vid):
    """31/12 (LCYvPdzFoe4) : vidéo dont le balayage complet ET la planche de fin regardée montrent qu'aucun écran de résultat n'existe
    (registre `data/non_sures/ecran_absent.json`, preuve et date obligatoires). Ce n'est pas un défaut de lecture."""
    f = RACINE / "data" / "non_sures" / "ecran_absent.json"
    return (json.loads(f.read_text("utf-8")) if f.exists() else {}).get(vid)


def images_archivees(vid, mode):
    return len(list(OCR.glob(f"{vid}_{SUFFIXE_IMAGE[mode]}")))


def balayage(vid, mode):
    """Ce qu'on sait de la recherche de l'écran : `complet`, `coupé`, `pas fait` (processed.json) + présence de la planche de fin."""
    f = RACINE / "data" / "processed.json"
    d = json.loads(f.read_text("utf-8")) if f.exists() else {}
    etat = ((d.get("videos", d).get(vid) or {}).get("pc") or {})
    cle = "balayage" if mode == "gb" else f"balayage_{mode}"
    fait = "coupé" if etat.get(f"{cle}_incomplet") else ("complet" if etat.get(cle) else "pas fait")
    planche = OCR / "fin" / f"{vid}_fin.jpg"
    return fait + (", planche de fin à regarder" if planche.exists() else ", pas de planche de fin")


def controler_acquis(semaine, ecrire=False):
    """23/12 : une ligne déjà « sûre » qui ne l'est plus = un échec qui REVIENT. Registre `data/non_sures/sures_acquises.json`
    (semaine|mode|vidéo -> chaîne), jamais purgé à la main. Une vidéo remplacée par une autre ligne sûre du même joueur n'est pas une
    régression. Retourne la liste des régressions."""
    base, registre = RACINE / "data" / "runs" / semaine, RACINE / "data" / "non_sures" / "sures_acquises.json"
    acquis = json.loads(registre.read_text("utf-8")) if registre.exists() else {}
    regressions = []
    for mode in MODES:
        f = base / f"{mode}.json"
        if not f.exists():
            continue
        lignes = json.loads(f.read_text("utf-8"))
        lignes = lignes if isinstance(lignes, list) else lignes.get("lignes", [])
        joueur = lambda l: l.get("channel_id") or l.get("channel") or l.get("player")
        sures = [l for l in lignes if l.get("confidence") == "sur"]
        videos_sures = {v for l in sures for v in (l.get("video_ids") or [l["video_id"]])}
        joueurs_surs = {joueur(l) for l in sures}
        for cle, j in sorted(acquis.items()):
            w, m, vid = cle.split("|")
            if (w, m) == (semaine, mode) and vid not in videos_sures and j not in joueurs_surs:
                regressions.append({"mode": mode, "video_id": vid, "joueur": j})
        for l in sures:
            for v in l.get("video_ids") or [l["video_id"]]:
                acquis[f"{semaine}|{mode}|{v}"] = joueur(l)
    if ecrire:
        registre.parent.mkdir(exist_ok=True)
        registre.write_text(json.dumps(acquis, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")
    return regressions


def non_sures(semaine):
    base = RACINE / "data" / "runs" / semaine
    sortie = []
    for mode in MODES:
        f = base / f"{mode}.json"
        if not f.exists():
            continue
        lignes = json.loads(f.read_text("utf-8"))
        lignes = lignes if isinstance(lignes, list) else lignes.get("lignes", [])
        for l in lignes:
            if l.get("confidence") == "sur":
                continue
            notes = l.get("notes")
            notes = notes.split("; ") if isinstance(notes, str) else notes
            code, libelle, regle = cause_de(notes)
            n = images_archivees(l["video_id"], mode)
            if code == "titre_seul" and n:
                libelle = "écran archivé mais aucune lecture exploitable (score du titre seulement)"
            code = code if not (code == "titre_seul" and n) else "ecran_archive_non_lu"
            statut = "regle" if regle else ("rejouable" if n else "images_absentes")
            if not n and ecran_absent(l["video_id"]):
                code, libelle, statut = "ecran_absent", "aucun écran de résultat dans la vidéo (balayage complet et fin regardée)", "regle"
            sortie.append({"mode": mode, "video_id": l["video_id"], "joueur": l.get("player") or l.get("channel"), "cause": code,
                           "libelle": libelle, "statut": statut, "images": n, "score_source": l.get("score_source"),
                           "recherche": balayage(l["video_id"], mode)})
    return sortie


def markdown(semaine, lignes, regressions=()):
    c = Counter((l["mode"], l["statut"]) for l in lignes)
    out = [f"# Vidéos non sûres, semaine {semaine}", "",
           "Généré par `pipeline/rapport_non_sures.py` (aucun appel YouTube). Barre « sûr » inchangée.", "",
           f"**RÉGRESSIONS (lignes déjà sûres qui ne le sont plus) : {len(regressions)}**"
           + "".join(f"\n- ALERTE {r['mode']} {r['video_id']} ({r['joueur']})" for r in regressions), "",
           "`images_absentes` ne veut PAS dire « écran absent de la vidéo » : ne jamais le conclure sans balayage complet ET planche de fin regardée.", "",
           "| Mode | non sûres | rejouables hors ligne | images absentes | règle (pas un défaut de lecture) |", "|---|---|---|---|---|"]
    for m in MODES:
        out.append(f"| {m.upper()} | {sum(v for (mm, _), v in c.items() if mm == m)} | {c[(m, 'rejouable')]} | {c[(m, 'images_absentes')]} | {c[(m, 'regle')]} |")
    inconnues = [l for l in lignes if l["cause"] == "inconnue"]
    out += ["", f"**Causes jamais vues : {len(inconnues)}**" + (" (à traiter : chercher la cause sur les images, corriger, ajouter un test)" if inconnues else ""), "",
            "| Mode | Vidéo | Joueur | Cause | Statut | Images | Recherche de l'écran |", "|---|---|---|---|---|---|---|"]
    for l in sorted(lignes, key=lambda x: (x["mode"], x["statut"], x["video_id"])):
        out.append(f"| {l['mode']} | {l['video_id']} | {l['joueur']} | {l['libelle']} | {l['statut']} | {l['images']} | {l['recherche']} |")
    return "\n".join(out) + "\n"


def main(argv):
    ecrire = "--ecrire" in argv
    args = [a for a in argv if not a.startswith("--")]
    semaine = args[0] if args else sorted(p.name for p in (RACINE / "data" / "runs").iterdir() if p.is_dir())[-1]
    lignes = non_sures(semaine)
    texte = markdown(semaine, lignes, controler_acquis(semaine, ecrire))
    print(texte)
    if ecrire:
        (RACINE / "docs" / "controle" / f"non-sures-{semaine}.md").write_text(texte, "utf-8")
        d = RACINE / "data" / "non_sures"
        d.mkdir(exist_ok=True)
        (d / f"{semaine}.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
