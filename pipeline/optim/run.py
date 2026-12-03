"""Optimisation d'une semaine (SPEC_OPTIM §6) : python3 pipeline/optim/run.py <semaine> <mode> [--run ID]

Sortie : videos/<semaine>/<mode>/optim/resultats.json et _rapport.md. Si la run de base n'est pas rejouable (chasseurs « inconnu »
dans le relevé de rotation, temps de phase absents), le statut est `non_calibre` : aucune variante n'est publiée, les raisons sont écrites."""
import json
import sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
from pipeline.optim import donnees  # noqa: E402


def diagnostic(semaine, mode, run_id=None):
    rot = RACINE / "data/rotations" / semaine / mode
    fichiers = sorted(p for p in rot.glob("*.json")) if rot.exists() else []
    if run_id:
        fichiers = [p for p in fichiers if p.stem == run_id]
    raisons, base = [], None
    if not fichiers:
        return {"statut": "non_calibre", "raisons": [f"aucun relevé de rotation dans data/rotations/{semaine}/{mode}/"], "base": None}
    for f in fichiers:
        r = json.loads(f.read_text(encoding="utf-8"))
        ev = [e for run in r.get("runs", []) for e in run.get("events", [])]
        inconnus = sum(1 for e in ev if e.get("hunter") == "inconnu")
        base = {"video_id": r.get("video_id"), "evenements": len(ev), "chasseur_inconnu": inconnus, "sans_skill_id": sum(1 for e in ev if not e.get("skill_id"))}
        if inconnus or base["sans_skill_id"]:
            raisons.append(f"{f.stem} : {inconnus}/{len(ev)} événements de chasseur « inconnu », {base['sans_skill_id']} sans `skill_id` : la rotation ne peut pas être rejouée")
        else:
            break
    raisons.append("temps de phase (écran Results) non versionnés dans un fichier lisible par `optim` : calibration impossible tant qu'ils ne sont pas relevés (rotation `phases`)")
    raisons.append("relevé d'animation (`anim_end`, `break_t`, `invuln`, SPEC_OPTIM §2) pas encore fait : durées d'animation en `hypothese` (plage 0,5-2 s)")
    return {"statut": "non_calibre", "raisons": raisons, "base": base}


def main(a):
    semaine, mode = a[0], a[1]
    run_id = a[a.index("--run") + 1] if "--run" in a else None
    d = diagnostic(semaine, mode, run_id)
    lv = donnees.leviers()
    d["leviers"] = dict(Counter(l["statut"] for l in lv))
    d["variantes"] = []
    sortie = RACINE / "videos" / semaine / mode / "optim"
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / "resultats.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rap = [f"# Optimisation {mode.upper()} {semaine} — {d['statut']}", "",
           "Moteur : `pipeline/optim/` (simulateur calibré, faisceau, recuit, Monte Carlo ; tests `test_optim.py`). Aucun chrono n'est garanti : seulement des écarts à la run de base.", "",
           "## Pourquoi aucune variante n'est publiée", ""] + [f"- {r}" for r in d["raisons"]] + ["",
           f"## Leviers ({len(lv)})", "", f"variable : {d['leviers'].get('variable', 0)} · fixe : {d['leviers'].get('fixe', 0)} · exclu : {d['leviers'].get('exclu', 0)} (`pipeline/config/optim.json`).", "",
           "## Non exploré / non modélisé", "", "- Buffs, Bris, surcharge et ombres ne sont pas extraits des textes de `data/db/` : seuls dégâts, recharges et PM le sont (`donnees.actions_chasseur`).",
           "- Équipes (SPEC §4.1) : l'énumération des 200 équipes n'est pas codée (dépend de l'extraction des buffs).", ""]
    (sortie / "_rapport.md").write_text("\n".join(rap), encoding="utf-8")
    print(d["statut"], "-", sortie)


if __name__ == "__main__":
    main(sys.argv[1:])
