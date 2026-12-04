"""v55 : rejoue la lecture d'un Results GB sur les images/textes publiés par le PC dans docs/essais/ocr (sans YouTube ni téléchargement).

    python3 pipeline/rejouer_ocr.py pqw3q_sOO9U JypGHz1DBZg [--semaine 2026-12-03] [--images]

Pour chaque vidéo : lit `docs/essais/ocr/<vid>_<étiquette>_<t>[_<type>].txt` (texte OCR de l'image entière), reconstruit les lectures,
retire les RC incohérents (`pc_fin.rejeter_incoherents`), fusionne les images (vote), et compare au relevé d'Alexis
(`data/verifications_alexis.json`). `--images` : lit aussi les zones ciblées sur les `.png`/`.jpg` voisins (tesseract requis, sur le PC).
Rien n'est écrit : le verdict s'affiche (code de sortie 1 si une valeur vérifiée par Alexis n'est pas retrouvée)."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ocr_ecrans  # noqa: E402
import pc  # noqa: E402
import pc_fin  # noqa: E402
import verifications  # noqa: E402
from donnees import RACINE, charger_config  # noqa: E402

NOM = re.compile(r"^(?P<vid>[\w-]{11})_(?P<etiq>.+?)_(?P<t>\d+(?:\.\d+)?)(?:_(?P<type>[a-z_]+))?$")


def images_du_dossier(dossier, vid):
    """[(t, chemin_txt)] triés par t."""
    sortie = []
    for f in Path(dossier).glob(f"{vid}_*.txt"):
        m = NOM.match(f.stem)
        if m:
            sortie.append((float(m["t"]), f))
    return sorted(sortie)


def rejouer(vid, config, dossier, semaine, avec_images=False):
    videos = json.loads((RACINE / "data" / "runs" / semaine / "_videos.json").read_text("utf-8"))
    meta = videos[vid] if isinstance(videos, dict) else next(v for v in videos if v.get("video_id") == vid)
    meta = {**meta, "video_id": vid}
    langs = pc.langues_ocr(meta, config["pc"]["images"])
    outils = pc.Outils(config["pc"]) if avec_images else None
    lectures = []
    for t, f in images_du_dossier(dossier, vid):
        texte = f.read_text("utf-8")
        zones = None
        png = next((p for p in (f.with_suffix(".png"), f.with_suffix(".jpg")) if p.exists()), None)
        type_ecran = ocr_ecrans.detecter(texte, config)
        if outils and png and type_ecran in pc.ZONES_TYPES:
            zones = pc.lire_zones_results(outils, str(png), config, type_ecran, texte, langs)
        ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, "video-complete", t, zones)
        lectures += [l for l in ls if pc._est_results_gb(l) or (l.get("detail") or {}).get("ecran") == "combat"]
    sans = pc_fin.rejeter_incoherents(lectures, [], vid, config)
    fusion = pc.fusionner_ecrans([], vid, sans, config, duree_s=None)
    return verifications.appliquer([l for l in fusion if l.get("mode") == "gb" and l.get("score") is not None], verifications.charger()), len(lectures)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--semaine", default="2026-12-03")
    ap.add_argument("--dossier", default=str(RACINE / "docs" / "essais" / "ocr"))
    ap.add_argument("--images", action="store_true")
    a = ap.parse_args(argv)
    config, verifs, echec = charger_config(), {v["video_id"]: v for v in verifications.charger()}, False
    for vid in a.videos:
        res, n = rejouer(vid, config, a.dossier, a.semaine, a.images)
        ref = verifs.get(vid)
        if n == 0:
            print(f"{vid} : aucune image dans {a.dossier} (en attente du PC) ; vérité Alexis {ref['score'] if ref else 'inconnue'}")
            continue
        lus = sorted({l["score"] for l in res})
        ok = ref is not None and lus == [ref["score"]]
        echec |= ref is not None and not ok
        print(f"{vid} : {n} lecture(s) d'image ; RC retenu(s) {lus or 'aucun'} ; vérité Alexis {ref['score'] if ref else 'inconnue'} -> "
              f"{'OK' if ok else 'ÉCART' if ref else 'à comparer'}")
        for l in res:
            print(f"   RC {l['score']} ({l['confidence']}) : {'; '.join(l.get('notes') or [])}")
    return 1 if echec else 0


if __name__ == "__main__":
    sys.exit(main())
