"""21/12/2026 : contrôle et purge du disque d'un PC (crash perso du 17/12 et du 20/12 19:40 : OSError 28 « No space left on device »).

Cause racine : seules les vidéos du cache (`.cache_pc`, plafond 15 Go) étaient purgées. Tout le reste grossissait sans limite sur un
SSD de 238 Go : dossiers temporaires `tmp*` laissés par un passage tué (vidéos téléchargées de plusieurs centaines de Mo),
`logs/pc.log`, `logs/ocr*`, patchs de réparation. Rien ne vérifiait l'espace libre avant d'écrire.

`controler` : en début de passage, si l'espace libre est sous `alerte_go`, purge (orphelins, journaux, cache vidéo) ; si c'est encore
sous `mini_go`, lève `DisquePlein` avec le détail des plus gros dossiers (le passage s'arrête proprement, avant d'écrire quoi que ce soit).
Module sans dépendance au reste du pipeline."""
import re
import shutil
import tempfile
import time
from pathlib import Path

DEFAUT = {"actif": True, "mini_go": 3.0, "alerte_go": 15.0, "tmp_heures": 12, "logs_jours": 3, "pc_log_max_mo": 20, "patch_jours": 14}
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

    retirer(_orphelins(tmp or tempfile.gettempdir(), 0 if urgence else c["tmp_heures"], maintenant), "temp orphelins")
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


def controler(racine, cfg_pc=None, tmp=None, libre=None):
    """Début de passage. Retourne la liste d'alertes (vide si tout va bien) ; lève `DisquePlein` si c'est trop juste pour travailler.
    `libre` (fonction chemin -> Go libres) est injectable pour les tests."""
    c = reglages(cfg_pc)
    if not c["actif"]:
        return []
    libre = libre or libre_go
    avant = libre(racine)
    if avant >= c["alerte_go"]:
        return []
    r = nettoyer(racine, c, tmp=tmp)
    apres = libre(racine)
    if apres < c["mini_go"]:
        r = nettoyer(racine, c, tmp=tmp, urgence=True)
        apres = libre(racine)
    if apres < c["mini_go"]:
        top = ", ".join(f"{n} {g:.1f} Go" for n, g in gros_dossiers(racine, tmp)[:4])
        raise DisquePlein(f"disque presque plein : {apres:.1f} Go libres (minimum {c['mini_go']:g} Go) ; plus gros : {top} ; "
                          f"à faire sur ce PC : vider la corbeille et lancer le Nettoyage de disque Windows")
    note = f"disque : {apres:.1f} Go libres (alerte sous {c['alerte_go']:g} Go)"
    if r["details"]:
        note += " ; purge auto : " + " ; ".join(r["details"])
    return [note]
