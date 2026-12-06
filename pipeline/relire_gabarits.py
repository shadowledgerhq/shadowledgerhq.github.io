"""06/12 : relit avec les gabarits de chiffres (`chiffres_gb`) les écrans Results GB déjà lus par le PC dont les images sont gardées
dans docs/essais/ocr, sans YouTube ni tesseract. Pour chaque run GB de `data/runs/<semaine>/_lectures.json` :

  candidats = votes tesseract de la run (`detail.votes`) + valeurs des gabarits sur ses images gardées (t_debut <= t <= t_fin) ;
  Final Score retenu seulement si TOUTES les combinaisons Player's Score + Successor + 6 Hunter Rank = Final Score exactes
  donnent le même Final Score (`ecrans.final_par_candidats`). Sinon rien ne change (jamais deviné).

Run retenue : `damage` = ce Final Score, `exact` (et `sur`) seulement avec un Rage Count lu sur >= 2 images sans conflit (même règle
que la fusion du PC, v47). Note « somme exacte par gabarits de chiffres : … ».

    python3 pipeline/relire_gabarits.py [--semaine 2026-12-03] [--ecrire]
Sans --ecrire : affiche seulement. Ensuite : python3 pipeline/classement.py <semaine>."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bandes_noires  # noqa: E402
import chiffres_gb  # noqa: E402
import ocr_ecrans  # noqa: E402
from donnees import RACINE, charger_config  # noqa: E402

NOM = re.compile(r"^(?P<vid>[\w-]{11})_(?P<etiq>.+?)_(?P<t>\d+(?:\.\d+)?)_(?P<type>gb_results(?:_partiel)?)$")
CHAMPS = ("player_score", "final_score") + tuple(f"hunter_rank_{k}" for k in range(1, 7))
NOTES_PERIMEES = ("contrôle GB : somme", "contrôle sans Hunter Rank", "Hunter Rank incohérents")


def images_results(dossier, vid, t0, t1):
    """[(t, image)] des Results GB gardés de la vidéo entre t0 et t1 (secondes)."""
    sortie = []
    for f in Path(dossier).glob(f"{vid}_*.jpg"):
        m = NOM.match(f.stem)
        if m and t0 - 0.5 <= float(m["t"]) <= t1 + 0.5:
            sortie.append((float(m["t"]), f))
    for f in Path(dossier).glob(f"{vid}_*.png"):
        m = NOM.match(f.stem)
        if m and t0 - 0.5 <= float(m["t"]) <= t1 + 0.5 and not f.with_suffix(".jpg").exists():
            sortie.append((float(m["t"]), f))
    return sorted(sortie)


def candidats_run(lec, config, dossier):
    d = lec.get("detail") or {}
    t0, t1 = d.get("t_debut", lec.get("t")), d.get("t_fin", lec.get("t"))
    if t0 is None or t1 is None:
        return {}, 0
    listes = []
    for _, f in images_results(dossier, lec["video_id"], t0, t1):
        txt = f.with_suffix(".txt")
        texte = txt.read_text("utf-8") if txt.exists() else ""
        succ = ocr_ecrans.mise_en_page_results(texte, config) == "successeur"
        cadre = bandes_noires.cadre_utile(str(f))
        listes.append(chiffres_gb.candidats_image(f, config, succ, cadre))
    return chiffres_gb.reunir(listes), len(listes)


def relire(lectures, config, dossier):
    """Modifie `lectures` en place ; retourne [(video_id, t, ancien Final Score, nouveau, exact)]."""
    faits = []
    for lec in lectures:
        d = lec.get("detail") or {}
        if lec.get("mode") != "gb" or lec.get("score") is None or not d.get("votes") or d.get("verifie_alexis"):
            continue
        gab, n = candidats_run(lec, config, dossier)
        if not gab:
            continue
        votes = {c: {v: k for v, k in (d["votes"].get(c) or [])} for c in CHAMPS}
        res = ocr_ecrans.resoudre_par_gabarits(votes, gab, d)
        if not res:
            continue
        choix, note = res
        rc_ok = (d.get("rc_images") or 0) >= 2 and "conflit de lecture : rage_count" not in (lec.get("notes") or [])
        ancien = lec.get("damage")
        if lec.get("exact") and ancien == choix["final_score"]:
            continue
        d["gabarits"] = gab
        d["player_score"] = choix["player_score"]
        d["hunter_ranks"] = [choix[f"hunter_rank_{k}"] for k in range(1, 7)]
        d["hunter_ranks_lus"] = 6
        if choix.get("successor_score") is not None:
            d["successor_score"], d["successeur_present"] = choix["successor_score"], True
        d["damage_exact"] = True
        notes = [x for x in lec.get("notes") or [] if not str(x).startswith(NOTES_PERIMEES)
                 and not (str(x).startswith("conflit de lecture : ") and str(x)[21:] in CHAMPS)]
        notes.append(f"{note} ; {n} image(s) gardée(s)")
        if not rc_ok:
            notes.append("somme corrigée : Rage Count lu sur une seule image")
        lec.update(damage=choix["final_score"], notes=notes, exact=rc_ok)
        if rc_ok:
            lec["confidence"] = "sur"
        faits.append((lec["video_id"], lec.get("t"), ancien, choix["final_score"], rc_ok))
    return faits


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--semaine", default="2026-12-03")
    ap.add_argument("--dossier", default=str(RACINE / "docs" / "essais" / "ocr"))
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args(argv)
    f = RACINE / "data" / "runs" / a.semaine / "_lectures.json"
    lectures = json.loads(f.read_text("utf-8"))
    faits = relire(lectures, charger_config(), a.dossier)
    for vid, t, ancien, nouveau, ok in faits:
        print(f"{vid} t={t} : Final Score {ancien} -> {nouveau} ({'exact' if ok else 'somme juste, RC sur une seule image'})")
    if not faits:
        print("rien à changer")
    if a.ecrire and faits:
        f.write_text(json.dumps(lectures, ensure_ascii=False, indent=2) + "\n", "utf-8")
        print(f"écrit : {f.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
