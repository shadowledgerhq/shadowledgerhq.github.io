"""21/12 : relit HORS LIGNE les écrans Results GB archivés (docs/essais/ocr) avec le code de lecture actuel, comme le ferait le PC : mêmes zones,
mêmes gabarits, même fusion (`ocr_ecrans.fusionner_results`), même barre « sûr ». Sert quand la lecture s'améliore (format large, Rage Count…)
ou quand une lecture a été perdue : aucune requête YouTube. Une image = un `t` distinct (jamais comptée deux fois).

    python3 pipeline/relire_images.py [--semaine 2026-12-17] [--videos id1,id2] [--ecrire]
Sans --ecrire : affiche seulement. Il faut tesseract et ffmpeg. Ensuite : python3 pipeline/classement.py <semaine>."""
import argparse
import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ocr_ecrans  # noqa: E402
import poc_palier  # noqa: E402
import pc_lecture  # noqa: E402
from donnees import RACINE, charger_config  # noqa: E402
from relire_gabarits import NOM  # noqa: E402

NOM_RECORD = re.compile(r"^(?P<vid>[\w-]{11})_.+?_(?P<t>\d+(?:\.\d+)?)_gb_record$")


def images_par_t(dossier, vid):
    """{t: image} des écrans Results GB archivés de la vidéo ; à `t` égal, le fichier le plus lourd (le mieux défini)."""
    par_t = {}
    for f in sorted(Path(dossier).glob(f"{vid}_*.jpg")):
        m = NOM.match(f.stem) or NOM_RECORD.match(f.stem)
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
    if type_ecran not in pc_lecture.RESULTATS_TYPES and type_ecran != "gb_record":
        return []
    with tempfile.TemporaryDirectory() as tmp:           # `recadrer` écrit à côté de l'image : jamais dans docs/essais/ocr
        png = Path(tmp) / f"{f.stem}.png"                 # vrai PNG : `Outils.dimensions` lit l'en-tête PNG (format large non vu sinon)
        cv2.imwrite(str(png), cv2.imread(str(f)))
        langs = pc_lecture.langues_ocr(meta, config["pc"]["images"])
        zones = pc_lecture.lire_zones_results(outils, png, config, type_ecran, texte, langs)
        ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, zones)
        pc_lecture._chasseurs_results(png, texte, config, meta, ls)
    # 24/12 (Eden) : le Personal Record archivé est relu aussi (il prouve les 2 groupes d'un joueur)
    return [l for l in ls if pc_lecture._est_results_gb(l) or (type_ecran == "gb_record" and l.get("score_source") == "record")]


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
        if l.get("score_source") == "record" and l.get("t") in ts:
            continue
        if pc_lecture._est_results_gb(l) and d.get("par_t"):
            reste = [p for p in d["par_t"] if p[0] not in ts]
            if not reste:
                continue
            l = {**l, "detail": {**d, "par_t": reste}}
        base.append(l)
    return garder_les_sures(anciennes, ocr_ecrans.fusionner_results(base + neuves, config))


def _sures(lectures):
    return {(l.get("score"), l.get("damage")) for l in lectures if pc_lecture._est_results_gb(l) and l.get("confidence") == "sur"}


def garder_les_sures(avant, apres):
    """25/12 (RaidenShadow sbOEhAEoOFM) : le PC avait lu 164 RC sûr sur 4 images ; la relecture hors ligne des JPEG archivés a lu 184 sur
    3 d'entre elles (popup de récompense) et l'a remplacé. Une relecture ne défait JAMAIS une lecture sûre : (RC, dégâts) doivent survivre."""
    return apres if _sures(avant) <= _sures(apres) else avant


def images_bot(dossier, vid):
    """{t: image} des écrans RESULT BOT archivés (`<vid>_<étape>_<t>_bot.jpg` + `.txt`) ; à `t` égal, le fichier le plus lourd."""
    par_t = {}
    for f in sorted(Path(dossier).glob(f"{vid}_*_bot.jpg")):
        m = re.fullmatch(rf"{re.escape(vid)}_[a-z0-9]+_(?P<t>\d+(?:\.\d+)?)_bot", f.stem)
        if m and f.with_suffix(".txt").exists():
            t = float(m["t"])
            t = int(t) if t.is_integer() else t
            if t not in par_t or f.stat().st_size > par_t[t].stat().st_size:
                par_t[t] = f
    return dict(sorted(par_t.items()))


def relire_video_bot(outils, vid, meta, lectures, config, dossier, source="video-complete"):
    """22/12 : relit HORS LIGNE les écrans RESULT BOT archivés de la vidéo avec le code actuel (gabarits + zones + texte archivé), comme
    `pc_lecture.lire_bot_suite`. Une lecture neuve remplace l'ancienne de même score (ses `par_t` s'additionnent : images non archivées
    gardées) ; la barre « sûr » est celle de `ocr_ecrans._repetition_bot_v27`, inchangée. Retourne la liste complète des lectures de la vidéo."""
    anciennes = [l for l in lectures if l["video_id"] == vid]
    neuves = []
    for t, f in images_bot(dossier, vid).items():
        texte = f.with_suffix(".txt").read_text("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / f"{f.stem}.png"
            cv2.imwrite(str(png), cv2.imread(str(f)))
            zb = pc_lecture.lire_zones_bot(outils, png, config)
            valide = ocr_ecrans.zones_bot_valides(zb)
            if ocr_ecrans.detecter(texte) == "bot" or valide:
                ls = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, {"armes_sjw_vides": pc_lecture.zone_armes_bot(png, config),
                                                                                     "bot": zb if valide else None})
                neuves += [l for l in ls if l["mode"] == "bot"]
    if not neuves:
        return anciennes
    base = []
    for l in anciennes:
        if l["mode"] == "bot" and any(n["score"] == l["score"] for n in neuves):
            for n in neuves:
                if n["score"] == l["score"]:
                    n.setdefault("detail", {})["par_t"] = sorted(set(n["detail"].get("par_t") or []) | set((l.get("detail") or {}).get("par_t") or []))
            continue
        base.append(l)
    return ocr_ecrans.dedoublonner_lectures(base + neuves)


def images_poc(dossier, vid):
    """{t: image} des écrans de palier POC archivés (`<vid>_<étape>_<t>_poc_palier.jpg` + `.txt`)."""
    par_t = {}
    for f in sorted(Path(dossier).glob(f"{vid}_*_poc_palier.jpg")):
        m = re.fullmatch(rf"{re.escape(vid)}_[a-z0-9]+_(?P<t>\d+(?:\.\d+)?)_poc_palier", f.stem)
        if m and f.with_suffix(".txt").exists():
            t = float(m["t"])
            t = int(t) if t.is_integer() else t
            if t not in par_t or f.stat().st_size > par_t[t].stat().st_size:
                par_t[t] = f
    return dict(sorted(par_t.items()))


def relire_video_poc(outils, vid, meta, lectures, config, dossier, source="video-complete"):
    """22/12 : relit HORS LIGNE les écrans de palier POC archivés (lecture par ancres `poc_palier.lire`, ~15 s l'image), comme `pc_lecture`.
    Les lectures POC de la vidéo sont remplacées par les neuves (même vote : `ocr_ecrans._repetition_palier`, barre inchangée)."""
    autres = [l for l in lectures if l["video_id"] == vid and l["mode"] != "poc"]
    neuves = []
    for t, f in images_poc(dossier, vid).items():
        texte = f.with_suffix(".txt").read_text("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / f"{f.stem}.png"
            cv2.imwrite(str(png), cv2.imread(str(f)))
            try:
                e = poc_palier.lire(outils, png, texte)
            except Exception as ex:                                   # lecture impossible : jamais une preuve
                print(f"{vid} t={t} : lecture impossible ({str(ex)[:80]})")
                continue
        e.pop("_candidats", None)
        if e:
            neuves += ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, {"palier": e})
    anciennes = [l for l in lectures if l["video_id"] == vid and l["mode"] == "poc"]
    if not neuves:
        return anciennes + autres
    texte_seul = [l for l in anciennes if l.get("t") is None]            # titre / description / miniature : pas des images, jamais perdues
    return ocr_ecrans.dedoublonner_lectures(autres + texte_seul + neuves)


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
    ap.add_argument("--non-sures", action="store_true", help="seulement les vidéos qui ont une ligne non sûre (ou aucune ligne) dans <mode>.json")
    ap.add_argument("--mode", choices=("gb", "bot", "poc"), default="gb")
    a = ap.parse_args(argv)
    import pc
    config = charger_config()
    base = RACINE / "data" / "runs" / a.semaine
    f = base / "_lectures.json"
    lectures, videos = json.loads(f.read_text("utf-8")), json.loads((base / "_videos.json").read_text("utf-8"))
    videos = videos if isinstance(videos, dict) else {v["video_id"]: v for v in videos}
    liste_images = {"bot": images_bot, "poc": images_poc}.get(a.mode, images_par_t)
    voulues = [v for v in a.videos.split(",") if v] or [v for v in videos if liste_images(a.dossier, v)]
    if a.non_sures:
        fl = base / f"{a.mode}.json"
        lignes = json.loads(fl.read_text("utf-8")) if fl.exists() else []
        sures = {l["video_id"] for l in lignes if l.get("confidence") == "sur"}
        sures -= {l["video_id"] for l in lignes if l.get("confidence") != "sur"}      # une vidéo à 2 runs dont 1 non sûre reste à relire
        voulues = [v for v in voulues if v not in sures]
    outils = pc.Outils(config["pc"])
    outils.cache = None

    def une(vid):
        if a.mode == "poc":
            return vid, relire_video_poc(outils, vid, {"video_id": vid, **videos[vid]}, lectures, config, a.dossier)
        if a.mode == "bot":
            return vid, relire_video_bot(outils, vid, {"video_id": vid, **videos[vid]}, lectures, config, a.dossier)
        return vid, relire_video(outils, vid, {"video_id": vid, **videos[vid]}, lectures, config, a.dossier)
    with ThreadPoolExecutor(4) as ex:
        faits = dict(ex.map(une, [v for v in voulues if v in videos]))
    for vid, ls in faits.items():
        for etat, liste in (("avant", [l for l in lectures if l["video_id"] == vid]), ("après", ls)):
            for l in liste:
                if a.mode in ("bot", "poc") and l["mode"] == a.mode:
                    print(f"{vid} {etat} t={l.get('t')} : {l.get('score')} {l.get('confidence')} {l.get('notes')}")
                elif a.mode == "gb" and pc_lecture._est_results_gb(l) and l.get("score") is not None:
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
