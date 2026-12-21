"""21/12 : relit HORS LIGNE les écrans Results GB archivés (docs/essais/ocr) avec le code de lecture actuel, comme le ferait le PC : mêmes zones,
mêmes gabarits, même fusion (`ocr_ecrans.fusionner_results`), même barre « sûr ». Sert quand la lecture s'améliore (format large, Rage Count…)
ou quand une lecture a été perdue : aucune requête YouTube. Une image = un `t` distinct (jamais comptée deux fois).

    python3 pipeline/relire_images.py [--semaine 2026-12-17] [--videos id1,id2] [--ecrire]
Sans --ecrire : affiche seulement. Il faut tesseract et ffmpeg. Ensuite : python3 pipeline/classement.py <semaine>."""
import argparse
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ocr_ecrans  # noqa: E402
import pc_lecture  # noqa: E402
from donnees import RACINE, charger_config  # noqa: E402
from relire_gabarits import NOM  # noqa: E402


def images_par_t(dossier, vid):
    """{t: image} des écrans Results GB archivés de la vidéo ; à `t` égal, le fichier le plus lourd (le mieux défini)."""
    par_t = {}
    for f in sorted(Path(dossier).glob(f"{vid}_*.jpg")):
        m = NOM.match(f.stem)
        if m and f.with_suffix(".txt").exists():
            t = float(m["t"])
            t = int(t) if t.is_integer() else t
            if t not in par_t or f.stat().st_size > par_t[t].stat().st_size:
                par_t[t] = f
    return dict(sorted(par_t.items()))


def lire_image(outils, f, t, meta, config, source):
    """Lectures d'UNE image archivée (texte OCR archivé + zones et gabarits relus maintenant)."""
    texte = f.with_suffix(".txt").read_text("utf-8")
    type_ecran = ocr_ecrans.detecter(texte)
    if type_ecran not in pc_lecture.RESULTATS_TYPES:
        return []
    with tempfile.TemporaryDirectory() as tmp:           # `recadrer` écrit à côté de l'image : jamais dans docs/essais/ocr
        png = Path(tmp) / f"{f.stem}.png"                 # vrai PNG : `Outils.dimensions` lit l'en-tête PNG (format large non vu sinon)
        cv2.imwrite(str(png), cv2.imread(str(f)))
        langs = pc_lecture.langues_ocr(meta, config["pc"]["images"])
        zones = pc_lecture.lire_zones_results(outils, png, config, type_ecran, texte, langs)
        ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, zones)
        pc_lecture._chasseurs_results(png, texte, config, meta, ls)
    return [l for l in ls if pc_lecture._est_results_gb(l)]


def relire_video(outils, vid, meta, lectures, config, dossier, neuves=None):
    """Lectures Results de la vidéo, refusionnées avec celles déjà connues. Retourne la liste complète des lectures de la vidéo."""
    anciennes = [l for l in lectures if l["video_id"] == vid]
    source = next((l["score_source"] for l in anciennes if pc_lecture._est_results_gb(l) and l.get("score") is not None), "video-complete")
    if neuves is None:
        neuves = [l for t, f in images_par_t(dossier, vid).items() for l in lire_image(outils, f, t, meta, config, source)]
    if not neuves:
        return anciennes
    ts = {l["t"] for l in neuves}
    base = []
    for l in anciennes:                                  # une image relue remplace son ancienne lecture ; les autres images sont gardées
        d = l.get("detail") or {}
        if pc_lecture._est_results_gb(l) and d.get("par_t"):
            reste = [p for p in d["par_t"] if p[0] not in ts]
            if not reste:
                continue
            l = {**l, "detail": {**d, "par_t": reste}}
        base.append(l)
    return ocr_ecrans.fusionner_results(base + neuves, config)


def resume(l):
    d = l.get("detail") or {}
    return (f"RC {l.get('score')} ({d.get('rc_images')} im.) ; Final {l.get('damage')} ({d.get('final_images')} im.) ; "
            f"{'EXACT' if l.get('exact') else 'non exact'} {l.get('confidence')}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--semaine", required=True)
    ap.add_argument("--videos", default="")
    ap.add_argument("--dossier", default=str(RACINE / "docs" / "essais" / "ocr"))
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args(argv)
    import pc
    config = charger_config()
    base = RACINE / "data" / "runs" / a.semaine
    f = base / "_lectures.json"
    lectures, videos = json.loads(f.read_text("utf-8")), json.loads((base / "_videos.json").read_text("utf-8"))
    videos = videos if isinstance(videos, dict) else {v["video_id"]: v for v in videos}
    voulues = [v for v in a.videos.split(",") if v] or [v for v in videos if images_par_t(a.dossier, v)]
    outils = pc.Outils(config["pc"])
    outils.cache = None

    def une(vid):
        return vid, relire_video(outils, vid, {"video_id": vid, **videos[vid]}, lectures, config, a.dossier)
    with ThreadPoolExecutor(4) as ex:
        faits = dict(ex.map(une, [v for v in voulues if v in videos]))
    for vid, ls in faits.items():
        for etat, liste in (("avant", [l for l in lectures if l["video_id"] == vid]), ("après", ls)):
            for l in liste:
                if pc_lecture._est_results_gb(l) and l.get("score") is not None:
                    print(f"{vid} {etat} t={l.get('t')} : {resume(l)}")
    if a.ecrire:
        gardees, vus = [], set()
        for l in lectures:                               # ordre du fichier conservé
            v = l["video_id"]
            if v not in faits:
                gardees.append(l)
            elif v not in vus:
                vus.add(v)
                gardees += faits[v]
        for v in faits:
            if v not in vus:
                gardees += faits[v]
        f.write_text(json.dumps(gardees, ensure_ascii=False, indent=2) + "\n", "utf-8")
        print(f"écrit : {f.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
