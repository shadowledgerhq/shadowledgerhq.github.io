"""v56 : diagnostic chiffré « pourquoi cette vidéo n'est-elle pas `sûre` ? » pour une semaine (lecture seule, aucun appel YouTube).

    python3 pipeline/diag_sur.py [AAAA-MM-JJ]     -> docs/essais/<date>-diagnostic-sur.md (écrase)

Cause d'une ligne de classement = notes du classement + détail de ses runs (`gb.json`, `poc.json`, `bot.json`) ; vidéos sans ligne =
`processed.json` (mode deviné, aucun écran Results lu). Une vidéo peut cumuler plusieurs causes ; la 1re de la liste est la principale."""
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]

CAUSES = [   # (code, libellé, motif sur les notes)
    ("autre_run", "l'autre run du joueur n'est pas confirmée (ou run provisoire d'une autre vidéo non lue)", r"ligne à vérifier car l'autre run|run provisoire"),
    ("final_illisible", "Final Score illisible, tronqué ou lu une seule fois", r"Final Score (illisible|implausible|lu tronqué|lu sur une seule image)|dégâts run \d inconnus|dégâts inconnus"),
    ("somme_gb", "somme Player's Score + Hunter Rank ≠ Final Score (un champ mal lu)", r"contrôle GB : somme"),
    ("rc_une_image", "Rage Count lu sur une seule image / sans écran Results stable", r"Rage Count lu sur une seule image"),
    ("conflit_lecture", "conflit de lecture OCR (Final Score, Player's Score ou Hunter Rank)", r"conflit de lecture"),
    ("hud_hors_plage", "Final Score hors de la plage du HUD de fin de run", r"hors de \[Points HUD"),
    ("boss", "boss illisible ou différent des autres runs", r"boss différent"),
    ("titre_seul", "score du titre seulement, écran Results jamais lu", r"score provisoire \((titre|description)\)|palier et % du titre|palier du titre"),
    ("run_faible", "écart improbable / run très faible (RC trop bas pour une vraie run)", r"écart improbable"),
    ("format", "format de vidéo non standard (écran Results non lisible)", r"format non standard"),
    ("autre_mode", "mode douteux (titre d'un autre mode)", r"autre mode probable"),
]


def causes_ligne(r, mode="gb"):
    notes = r.get("notes") or ""
    notes = "; ".join(notes) if isinstance(notes, list) else notes
    trouvees = [(c, lib) for c, lib, motif in CAUSES if re.search(motif, notes) and (mode == "gb" or c not in ("final_illisible", "somme_gb"))]
    if mode == "gb" and (r.get("runs_detail") or []) and any(d.get("damage") is None for d in r["runs_detail"]) and not any(c == "final_illisible" for c, _ in trouvees):
        trouvees.append(("final_illisible", CAUSES[1][1]))
    return trouvees


def charger(p, defaut):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaut


def rapport(semaine, racine=RACINE):
    base = Path(racine) / "data" / "runs" / semaine
    videos, processed = charger(base / "_videos.json", {}), charger(Path(racine) / "data" / "processed.json", {})
    lignes, sortie = [], [f"# Diagnostic « sûr / à vérifier » — semaine {semaine} (généré le {date.today().isoformat()}, v56)", ""]
    for mode in ("gb", "poc", "bot"):
        for r in charger(base / f"{mode}.json", []):
            lignes.append((mode, r))
    classees = {v for _, r in lignes for v in r.get("video_ids") or [r.get("video_id")]}
    sortie += ["## Lignes classées", "", "| mode | joueur | total | confiance | causes (la 1re est la principale) |", "|---|---|---|---|---|"]
    compte, par_mode = Counter(), Counter()
    for mode, r in lignes:
        cs = [] if r["confidence"] == "sur" else causes_ligne(r, mode)
        par_mode[(mode, r["confidence"])] += 1
        for c, _ in cs:
            compte[(mode, c)] += 1
        sortie.append(f"| {mode} | {r['player']} | {r['score']['total']} | {r['confidence']} | {' ; '.join(c for c, _ in cs) or ('—' if r['confidence'] == 'sur' else 'à examiner')} |")
    sortie += ["", "## Effectifs par cause (lignes `a_verifier`)", "", "| mode | cause | lignes | explication |", "|---|---|---|---|"]
    libs = {c: lib for c, lib, _ in CAUSES}
    for (mode, c), n in sorted(compte.items(), key=lambda kv: (kv[0][0], -kv[1])):
        sortie.append(f"| {mode} | {c} | {n} | {libs[c]} |")
    sortie += ["", "## Sûr / à vérifier par mode", ""] + [f"- {mode} : {par_mode[(mode, 'sur')]} sûre(s), {par_mode[(mode, 'a_verifier')]} à vérifier" for mode in ("gb", "poc", "bot")]
    sans_ligne = [(k, p) for k, p in processed.items() if p.get("week") == semaine and k not in classees and p.get("status") == "en_cours" and p.get("modes")]
    sortie += ["", f"## Vidéos de mode GB/POC/BOT sans ligne de classement ({len(sans_ligne)})", "", "| vidéo | modes | tri | titre |", "|---|---|---|---|"]
    for k, p in sorted(sans_ligne, key=lambda kv: kv[0]):
        sortie.append(f"| {k} | {','.join(p['modes'])} | {p.get('last_tri')} | {(videos.get(k) or {}).get('title', '')[:60]} |")
    return "\n".join(sortie) + "\n"


if __name__ == "__main__":
    sem = sys.argv[1] if len(sys.argv) > 1 else "2026-12-03"
    dest = RACINE / "docs" / "essais" / f"{date.today().isoformat()}-diagnostic-sur.md"
    dest.write_text(rapport(sem), encoding="utf-8")
    print(f"écrit : {dest.relative_to(RACINE)}")
