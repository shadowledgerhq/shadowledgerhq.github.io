"""21/12/2026 : contrôle et purge du disque d'un PC (crash perso du 17/12 et du 20/12 19:40 : OSError 28 « No space left on device »).

Cause racine : seules les vidéos du cache (`.cache_pc`, plafond 15 Go) étaient purgées. Tout le reste grossissait sans limite sur un
SSD de 238 Go : dossiers temporaires `tmp*` laissés par un passage tué (vidéos téléchargées de plusieurs centaines de Mo),
`logs/pc.log`, `logs/ocr*`, patchs de réparation. Rien ne vérifiait l'espace libre avant d'écrire.

`controler` : en début de passage, si l'espace libre est sous `alerte_go`, purge (orphelins, journaux, cache vidéo) ; si c'est encore
sous `mini_go`, lève `DisquePlein` avec le détail des plus gros dossiers (le passage s'arrête proprement, avant d'écrire quoi que ce soit).

24/12 (pc lycée, 2,9 Go libres) : le dépôt pèse 1,7 Go dont 0,66 Go d'images de preuve (`docs/essais/ocr`) qui grossissent à chaque
passage et qu'un renfort ne relit jamais : un renfort à l'étroit ne les garde plus sur son disque (`alleger`, git sparse-checkout ; rien
n'est supprimé du dépôt). S'ajoutent les caches Windows qui se régénèrent, et la mesure des gros dossiers HORS dépôt dans la note du
passage pour savoir ce qui remplit le reste.
Module sans dépendance au reste du pipeline."""
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

DEFAUT = {"actif": True, "mini_go": 2.0, "alerte_go": 15.0, "cache_mini_go": 5.0, "temp_vieux_jours": 7, "tmp_heures": 12, "logs_jours": 3, "pc_log_max_mo": 20, "patch_jours": 14, "cache_etroit_heures": 48}
GO = 1e9
MODELE_TMP = re.compile(r"^tmp[a-z0-9_]{6,10}$")


class DisquePlein(OSError):
    """Espace libre insuffisant pour un passage : arrêt propre avant d'écrire (message lisible dans le rapport)."""


def reglages(cfg_pc):
    return {**DEFAUT, **((cfg_pc or {}).get("disque") or {})}


def taille(chemin):
    chemin = Path(chemin)
    try:
        if chemin.is_file():
            return chemin.stat().st_size
        return sum(f.stat().st_size for f in chemin.rglob("*") if f.is_file())
    except OSError:
        return 0


def libre_go(chemin):
    return shutil.disk_usage(chemin).free / GO


def gros_dossiers(racine, tmp=None):
    """[(nom, Go)] des endroits que le pipeline remplit, du plus gros au plus petit (pour savoir QUI remplit le disque)."""
    racine = Path(racine)
    tmp = Path(tmp) if tmp else Path(tempfile.gettempdir())
    lieux = {n: racine / n for n in (".cache_pc", "logs", ".git", "data", "docs", "builds", "exports")}
    t = sum(taille(p) for p in _orphelins(tmp, 0))
    res = [(n, taille(p) / GO) for n, p in lieux.items() if p.exists()] + [("temp (tmp*)", t / GO)]
    return sorted(res, key=lambda x: -x[1])


def _orphelins(tmp, heures, maintenant=None):
    maintenant = maintenant or time.time()
    try:
        enfants = list(Path(tmp).iterdir())
    except OSError:
        return []
    return [p for p in enfants if p.is_dir() and MODELE_TMP.match(p.name) and maintenant - _mtime(p) > heures * 3600]


def _mtime(p):
    try:
        return p.stat().st_mtime
    except OSError:
        return time.time()


def _supprimer(p):
    try:
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        else:
            p.unlink(missing_ok=True)
        return not p.exists()
    except OSError:
        return False


def _caches_systeme():
    """Caches qui se reconstruisent seuls (pip, yt-dlp). Jamais la corbeille, Téléchargements ni les cookies du navigateur."""
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return []
    chemins = [Path(local) / "pip" / "cache", Path.home() / ".cache" / "yt-dlp", Path(local) / "yt-dlp" / "Cache"]
    return [p for p in chemins if p.is_dir()]


def hors_depot(tmp=None):
    """[(nom, Go)] des gros consommateurs hors dépôt (mesure seule, rien n'est supprimé) : pour trouver ce qui remplit un PC."""
    local, systeme = os.environ.get("LOCALAPPDATA"), os.environ.get("SystemDrive")
    if not local:
        return []
    lieux = {"temp": Path(tmp or tempfile.gettempdir()), "Téléchargements": Path.home() / "Downloads",
             "Firefox": Path(local) / "Mozilla" / "Firefox" / "Profiles"}
    if systeme:
        racine = Path(systeme + os.sep)
        lieux.update({"mises à jour Windows": racine / "Windows" / "SoftwareDistribution" / "Download",
                      "corbeille": racine / "$Recycle.Bin", "Windows.old": racine / "Windows.old",
                      "fichier d'échange": racine / "pagefile.sys", "veille prolongée": racine / "hiberfil.sys"})
    res = [(n, taille(p) / GO) for n, p in lieux.items()]
    return sorted((x for x in res if x[1] >= 0.1), key=lambda x: -x[1])


def alleger(racine, run=subprocess.run):
    """Retire de l'arbre de travail (pas du dépôt) les images de preuve `docs/essais/ocr`. Une seule fois ; retourne True si fait."""
    racine = Path(racine)
    if not (racine / ".git").exists():
        return False
    def git(*a):
        return run(["git", *a], cwd=racine, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    try:
        if git("config", "--get", "core.sparseCheckout").stdout.strip() == "true":
            return False
        return git("sparse-checkout", "set", "--no-cone", "/*", "!/docs/essais/ocr/").returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def nettoyer(racine, cfg=None, tmp=None, maintenant=None, urgence=False):
    """Supprime ce qui se régénère : temp orphelins, vieux journaux/images OCR/patchs, `pc.log` trop gros, vidéos du cache (toutes si
    `urgence`). Retourne {"liberes_go": x, "details": [...]} ; ne touche jamais à data/ ni au code."""
    c = {**DEFAUT, **(cfg or {})}
    racine = Path(racine)
    maintenant = maintenant or time.time()
    avant, details = 0, []

    def retirer(chemins, nom):
        nonlocal avant
        n, t = 0, 0
        for p in chemins:
            s = taille(p)
            if _supprimer(p):
                n, t = n + 1, t + s
        if n:
            avant += t
            details.append(f"{nom} : {n} élément(s), {t / GO:.2f} Go")

    tmp = tmp or tempfile.gettempdir()
    retirer(_orphelins(tmp, 0 if urgence else c["tmp_heures"], maintenant), "temp orphelins")
    try:
        vieux = [p for p in Path(tmp).iterdir() if not p.name.startswith("sla_") and maintenant - _mtime(p) > c["temp_vieux_jours"] * 86400]
    except OSError:
        vieux = []
    retirer(vieux, f"temp de plus de {c['temp_vieux_jours']} jours")
    retirer(_caches_systeme(), "caches pip / yt-dlp")
    logs = racine / "logs"
    for sous in ("ocr", "ocr_diag"):
        d = logs / sous
        if d.is_dir():
            retirer([p for p in d.iterdir() if urgence or maintenant - _mtime(p) > c["logs_jours"] * 86400], f"logs/{sous}")
    if logs.is_dir():
        retirer([p for p in logs.glob("avant_reparation_*.patch") if maintenant - _mtime(p) > c["patch_jours"] * 86400], "patchs de réparation")
        journal = logs / "pc.log"
        if journal.is_file() and journal.stat().st_size > c["pc_log_max_mo"] * 1e6:
            try:
                with open(journal, "rb") as f:
                    f.seek(-int(1e6), 2)
                    fin = f.read()
                gros = journal.stat().st_size
                journal.write_bytes(fin)
                avant += gros - len(fin)
                details.append(f"logs/pc.log : réduit à 1 Mo (était {gros / 1e6:.0f} Mo)")
            except OSError:
                pass
    cache = racine / ".cache_pc" / "videos"
    if cache.is_dir():
        fichiers = sorted((f for f in cache.rglob("*") if f.is_file()), key=_mtime)
        if urgence:
            retirer(fichiers, "cache vidéos (urgence)")
    return {"liberes_go": avant / GO, "details": details}


def rogner_cache(racine, cfg, libre, maintenant=None):
    """30/12 (pc lycée, 11,7 Go libres) : sous `alerte_go`, les vidéos du cache pas utilisées depuis `cache_etroit_heures` partent, les plus
    anciennes d'abord, jusqu'à repasser le seuil (sinon elles restaient 10 jours, jusqu'à 15 Go). Elles se retéléchargent au besoin ; les
    images Results (dépôt) et le texte OCR (`ocr.sqlite`) restent. Retourne la ligne de détail, ou None."""
    maintenant = maintenant or time.time()
    dossier = Path(racine) / ".cache_pc" / "videos"
    if not dossier.is_dir():
        return None
    n, t = 0, 0
    for f in sorted((f for f in dossier.rglob("*") if f.is_file()), key=_mtime):
        if libre(racine) >= cfg["alerte_go"] or maintenant - _mtime(f) <= cfg["cache_etroit_heures"] * 3600:
            break
        s = taille(f)
        if _supprimer(f):
            n, t = n + 1, t + s
    return f"cache vidéos ancien : {n} élément(s), {t / GO:.2f} Go" if n else None


def part_pipeline(racine):
    """Ce que le pipeline occupe lui-même (vidéos en cache, dépôt, journaux), pour le comparer au reste dans la note du passage."""
    racine = Path(racine)
    cache, journaux, total = (taille(racine / ".cache_pc"), taille(racine / "logs"), taille(racine))
    return f"pipeline : {total / GO:.1f} Go (dont cache vidéos {cache / GO:.1f}, journaux {journaux / GO:.1f})"


def controler(racine, cfg_pc=None, tmp=None, libre=None, renfort=False):
    """Début de passage. Retourne la liste d'alertes (vide si tout va bien) ; lève `DisquePlein` si c'est trop juste pour travailler.
    `libre` (fonction chemin -> Go libres) est injectable pour les tests."""
    c = reglages(cfg_pc)
    if not c["actif"]:
        return []
    libre = libre or libre_go
    avant = libre(racine)
    if avant >= c["alerte_go"]:
        return []
    allege = renfort and alleger(racine)
    r = nettoyer(racine, c, tmp=tmp)
    ancien = rogner_cache(racine, c, libre)
    if ancien:
        r["details"].append(ancien)
    apres = libre(racine)
    if apres < c["cache_mini_go"]:
        r = nettoyer(racine, c, tmp=tmp, urgence=True)
        apres = libre(racine)
    if apres < c["mini_go"]:
        top = ", ".join(f"{n} {g:.1f} Go" for n, g in gros_dossiers(racine, tmp)[:4])
        top = ", ".join([top, *(f"{n} {g:.1f} Go" for n, g in hors_depot(tmp)[:4])])
        raise DisquePlein(f"disque presque plein : {apres:.1f} Go libres (minimum {c['mini_go']:g} Go) ; plus gros : {top} ; "
                          f"à faire sur ce PC : vider la corbeille et lancer le Nettoyage de disque Windows")
    note = f"disque : {apres:.1f} Go libres (alerte sous {c['alerte_go']:g} Go)"
    if allege:
        note += " ; images de preuve retirées de ce PC (elles restent sur GitHub)"
    if r["details"]:
        note += " ; purge auto : " + " ; ".join(r["details"])
    note += " ; " + part_pipeline(racine)
    dehors = hors_depot(tmp)
    if dehors:
        note += " ; hors dépôt : " + ", ".join(f"{n} {g:.1f} Go" for n, g in dehors[:5])
    return [note]
