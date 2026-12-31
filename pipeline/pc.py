"""Passages du PC d'Alexis — docs/SPEC_ETAPE1.md §6 et §2.1.

  python3 pipeline/pc.py daily  [--no-git] [--whisper] [--max N] [--garder-ocr]   (planificateur du pc perso : 08:00, 16:00, 00:00 ; mercredi 22:00 ; weekly jeudi 01:00, qui attend le weekly GitHub)
  python3 pipeline/pc.py weekly [--no-git] [--whisper] [--max N]   (planificateur, jeudi 01:15)

Chaque passage : git pull --rebase -> sous-titres (yt-dlp) [+ Whisper] sur les vidéos `en_cours`
et `pc_needed` -> tris 3-4 (images : yt-dlp + ffmpeg + tesseract, OCR sur l'image entière, recadrages
[EN ATTENTE]) -> classement -> rapport -> git push. `weekly` travaille sur la semaine écoulée, puis la gèle si `pc.geler` est vrai
(faux tant que l'OCR n'est pas codé), et ouvre la nouvelle semaine.
PC éteint : rien n'est perdu, le passage suivant reprend ce qui est `en_cours`.
Outils externes : git, yt-dlp (obligatoires), ffmpeg + tesseract (tris 3-4), whisper (facultatif). Python >= 3.9, `pip install tzdata` sous Windows.
"""
import argparse
import copy
import contextlib
import hashlib
import html
import functools
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 05/12 : lancé en script, ce fichier est le module `__main__`. Sans cet alias, un `import pc` / `from pc import …` tardif
# (ordre_pc, fusion_pc…) rechargeait pc.py DEPUIS LE DISQUE : après un pull en cours de passage, la nouvelle version de pc.py
# était chargée avec l'ancien pc_rapport déjà en mémoire -> « cannot import name 'raison_zero' » (pc boulot, 18h00).
if __name__ == "__main__":
    sys.modules.setdefault("pc", sys.modules[__name__])

import classement
from donnees import CONFIG_PC_LOCALE, RACINE, Donnees, JsonAbime, ajouter_rejet, charger_config, lire_json
from etape1 import ecrire_rapport, ouvrir_semaine
from semaine import PARIS, id_semaine, iso_utc, maintenant, parse_iso, semaine_precedente
import libelles_inconnus
import miniature
import chrono_bot
import ocr_ecrans
import poc_palier
import rotation
import elements
import elements_hud
import hunters_results
import ordre_pc
import fusion_pc
import pc_prioritaires
import pc_builds_auto
import pc_cache
import pc_disque
import pc_langues
import pc_fin
import pc_pause
import pc_rejets
import pc_rapport
import pc_reparer
import pc_preuve_fin
import pc_reseau
import rapport_pc
import relectures
import tri1
from tri1 import lectures_texte
import hud_bot
from pc_planif import (FICHIER_RELANCE, FICHIER_REPORT, NOM_TACHE_RELANCE, empecher_veille, planifier_windows,  # noqa: F401  (ré-exports)
                       programmer_relance, programmer_report, relance_manquee, reporter_relance_verrou)
from pc_rejets import (annoter_non_verifies, regle_sous_titres, rejeter_actualites, rejeter_sans_score, rejeter_titre)  # noqa: F401  (ré-exports)
from pc_lecture import (ARCHIVE_RESULTATS, OcrTropLent, langue_video, SOURCES_RESULTATS, MARQUEURS_ECRAN, ZONES_TEXTE, RESULTATS_TYPES, ZONES_TYPES, _elements_hud, _chasseurs_results, _est_results_gb, langues_ocr, ressemble_ecran, _ocr_image, lire_zones_results, zone_armes_bot, _bot_texte_complet, recadrer_bot, lire_zones_bot, _garder, palier_confirme, lire_palier, lire_palier_suite, lire_results_gb, lire_bot_suite, balayer_bot, balayer_palier, departs_guides, departs_chapitres, balayer_fenetres, balayer_results, GARDER_VIDE, lire_hud_bot)  # noqa: F401  (ré-exports)
from pc_rapport import (raison_zero, bloquante, entete_etat, lignes_exports_deplaces, resume_gb, semaine_du_passage, signaler_crash, signaler_echec)  # noqa: F401  (ré-exports)


def pid_vivant(pid):
    """Un processus d'identifiant `pid` tourne-t-il ? (Sous Windows `os.kill(pid, 0)` TUERAIT le processus : OpenProcess à la place.)"""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            ctypes.windll.kernel32.CloseHandle(h)
            return True
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class Verrou:
    """Un seul passage PC à la fois (daily, weekly, builds, essais) : fichier `logs/pc.lock` (PID, passage, début), créé de
    façon atomique. Verrou périmé (processus mort ou plus de `max_h` heures) : repris. `prendre()` -> (ok, texte du détenteur)."""

    def __init__(self, chemin, max_h=12):
        self.chemin, self.max_h, self.pris = Path(chemin), max_h, False
        self.perime = None          # v26 : détenteur d'un verrou périmé repris (passage interrompu : PC éteint, fenêtre fermée)

    def _detenteur(self):
        try:
            d = json.loads(self.chemin.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def prendre(self, nom, maintenant_ts=None):
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        ts = time.time() if maintenant_ts is None else maintenant_ts
        for _ in range(2):
            try:
                fd = os.open(str(self.chemin), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                d = self._detenteur()
                age_h = (ts - d.get("debut", 0)) / 3600
                if d.get("pid") and pid_vivant(int(d["pid"])) and age_h < self.max_h:
                    return False, f"{d.get('passage', '?')} (PID {d['pid']}, depuis {age_h * 60:.0f} min)"
                self.perime = d or None
                try:
                    self.chemin.unlink()                    # périmé : processus mort, ou trop ancien
                except FileNotFoundError:
                    pass
                continue
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"pid": os.getpid(), "passage": nom, "debut": ts}, f)
            self.pris = True
            return True, ""
        return False, "verrou illisible"

    def liberer(self):
        if self.pris:
            self.pris = False
            try:
                if self._detenteur().get("pid") == os.getpid():
                    self.chemin.unlink()
            except OSError:
                pass


class OutilAbsent(Exception):
    pass


class GitErreur(Exception):
    pass



REFUS_MAX = 3          # refus YouTube d'une même vidéo avant de ne plus la télécharger


def est_429(e):
    """YouTube limite ou bloque cette adresse : HTTP 429, ou anti-bot (« Sign in to confirm you're not a bot »,
    `-do-i-pass-cookies-to-yt-dlp`). Le lot s'arrête et les vidéos restantes sont reportées (rien n'est marqué)."""
    t = str(e).lower()
    if "confirm your age" in t:          # vidéo à limite d'âge : propre à la vidéo, pas un anti-bot
        return False
    return "429" in t or "too many requests" in t or "not a bot" in t or "pass-cookies" in t or "sign in to confirm" in t


def message_erreur(stderr, n=400):
    """05/12 : texte d'erreur d'un outil pour le rapport. yt-dlp met la cause au début de la ligne « ERROR: » (« Sign in to confirm
    you're not a bot », « members-only », « age »…) et l'aide sur les cookies à la fin : garder les 200 derniers caractères
    cachait la cause (capture pc-lycee). Lignes « ERROR: » d'abord, sinon la fin du texte."""
    t = (stderr or "").strip()
    erreurs = [l.strip() for l in t.splitlines() if l.strip().startswith("ERROR:")]
    return (" | ".join(erreurs)[:n] if erreurs else t[-200:]).strip()


def nature_blocage(e):
    """05/12 : nature précise du refus, pour le rapport (diagnostic : volume de requêtes ou vérification du compte/cookies)."""
    t = str(e).lower()
    if "not a bot" in t or "sign in to confirm" in t or "pass-cookies" in t:
        return "vérification « not a bot » (cookies refusés ou expirés ?)"
    if "429" in t or "too many requests" in t:
        return "HTTP 429 (trop de requêtes)"
    return "refus YouTube"


# 05/12 : options « polies » ajoutées aux appels yt-dlp qui téléchargent ou lisent une page (pas aux tests ni à la sonde) :
# 1 s entre requêtes de page/API et peu de nouvelles tentatives, espacées (yt-dlp réessaie 10 fois par défaut : sur un 429, chaque essai
# prolonge la limite). Recommandation yt-dlp (wiki Extractors, « rate limit ») : 5-10 s entre téléchargements (pc.pause_s = 20 s ici).
POLITESSE_DEFAUT = ["--socket-timeout", "60", "--sleep-requests", "1", "--retries", "3", "--fragment-retries", "3", "--extractor-retries", "1",
                    "--retry-sleep", "http:exp=10:60", "--retry-sleep", "fragment:exp=10:60", "--retry-sleep", "extractor:30"]


ANTI_ETRANGLEMENT = ["--throttled-rate", "100K", "--http-chunk-size", "10M"]       # téléchargements de vidéos seulement (cf. Outils.telecharger)

# 09/12 : `subprocess.run(timeout=…)` ne tue que le processus lancé, pas ses enfants (sous Windows, yt-dlp -> ffmpeg de fusion ;
# `cmd /c` -> python). Un enfant resté en vie continue de manger CPU/RAM (perso : 4 Go) et fait expirer l'outil suivant : le
# ffmpeg « scale » d'une seule image a dépassé 60 s au passage perso du 09/12 00:01. On tue donc l'arbre entier.
def diag_file(d, week, suivi_file, git=None):
    """10/12 : un passage qui dit « file vide » alors que processed.json (sur le disque du PC, après pull) a des vidéos `en_cours` à lire est
    contradictoire (lycée 20:17 : file 0 alors que 12 GB étaient en file depuis 20:09). Retourne (nb en attente sur disque, tête git courte, raison ou None)."""
    try:
        n = len(en_attente_pc(d.processed(), week))
    except Exception:
        n = None
    try:
        tete = git._run("rev-parse", "--short", "HEAD").strip() if git else None
    except Exception:
        tete = None
    raison = None
    if n and not any(suivi_file.get(k) for k in ("file", "laissees", "autre_pc")):
        raison = f"INCOHÉRENT : file vue 0 mais {n} vidéo(s) en attente sur le disque du PC (dépôt pas à jour, passage arrêté tôt ou règle de file ?)"
    return n, tete, raison


def en_attente_pc(processed, week):
    return [v for v, p in processed.items() if p.get("week") == week and p.get("status") == "en_cours" and p.get("pc_needed")
            and (p.get("pc") or {}).get("tri4") not in ("fait", "inutile")]


def uptime_h():
    """Heures depuis le démarrage de Windows (None si illisible). 09/12 : écrit dans la note du PC pour qu'un PC muet puis revenu
    dise lui-même s'il a redémarré (mise à jour Windows : session fermée, tâches planifiées muettes jusqu'à la connexion)."""
    try:
        if os.name == "nt":
            import ctypes
            f = ctypes.windll.kernel32.GetTickCount64
            f.restype = ctypes.c_ulonglong
            return round(f() / 3_600_000, 1)
        return round(float(Path("/proc/uptime").read_text().split()[0]) / 3600, 1)
    except Exception:
        return None


def tuer_arbre(pid):
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30)
        else:
            os.killpg(pid, signal.SIGKILL)
    except Exception:
        pass


def lancer_arbre(cmd, timeout=None, env=None, **_):
    """Comme `run` de subprocess (sortie capturée en texte, stdin fermé), mais un dépassement de délai tue aussi les
    processus enfants. Même exception (`subprocess.TimeoutExpired`) et même résultat (`CompletedProcess`)."""
    plus = {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True,
                         encoding="utf-8", errors="replace", env=env, **plus)
    try:
        sortie, erreur = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        tuer_arbre(p.pid)
        try:
            p.kill()
        except OSError:
            pass
        try:
            p.communicate(timeout=10)
        except Exception:
            pass
        raise subprocess.TimeoutExpired(cmd, timeout)
    except BaseException:
        tuer_arbre(p.pid)
        raise
    return subprocess.CompletedProcess(cmd, p.returncode, sortie, erreur)


# --- essai des réglages yt-dlp (anti-bot) ----------------------------------------------------

def strategies_ytdlp(avec_node=False, profils_ff=None):
    """Réglages yt-dlp essayés dans l'ordre. `--js-runtimes node` si Node.js est installé et pas Deno (YouTube exige
    un moteur JavaScript). Cookies : Firefox d'abord (Chrome/Edge récents chiffrent leurs cookies, lecture souvent impossible).
    Si un profil Firefox connecté à YouTube existe (`pc_cookies`), les réglages avec ses cookies passent AVANT les réglages sans cookies
    (sinon un réglage sans cookies « réussit » et est enregistré à la place) ; le profil est aussi essayé par son chemin exact."""
    base = ["--js-runtimes", "node"] if avec_node else []
    imp = ["--impersonate", "chrome"]
    firefox = [("cookies de firefox", base + imp + ["--cookies-from-browser", "firefox"])]
    for prof in profils_ff or []:
        firefox.append((f"cookies de firefox (profil {Path(prof).name})", base + imp + ["--cookies-from-browser", f"firefox:{prof}"]))
    sans = [("réglages par défaut", base), ("imitation de Chrome", base + imp)]
    autres = [(f"cookies de {nav}", base + imp + ["--cookies-from-browser", nav]) for nav in ("edge", "chrome", "brave")]
    if profils_ff:
        return firefox + autres + sans
    return sans + firefox[:1] + autres


def a_format_video(sortie):
    """Vrai si `yt-dlp -F` liste un vrai format vidéo (pas seulement les vignettes « mhtml »)."""
    return any(("video only" in l or re.search(r"\b(mp4|webm)\b", l)) and "mhtml" not in l and re.search(r"\b\d{3,4}x\d{3,4}\b", l)
               for l in sortie.splitlines())


def options_js():
    """YouTube exige un moteur JavaScript : Deno (pris par défaut), sinon Node.js ; [] si Deno présent. None si aucun des deux."""
    if shutil.which("deno"):
        return []
    return ["--js-runtimes", "node"] if shutil.which("node") else None


def tester_ytdlp(cfg_pc, video_id, executer=subprocess.run, journal=print, etat=None):
    """Teste chaque réglage avec `yt-dlp -F` (aucun téléchargement) sur une vidéo ; retourne la liste d'options qui marche
    (ou None). S'arrête au premier succès complet (formats + sous-titres). v51 (03/12) : si aucun réglage n'a les sous-titres
    mais qu'un réglage lit les formats, ce réglage est retenu quand même (vidéos et images seulement) et `etat["sous_titres"]`
    vaut False : les passages sautent alors les sous-titres (l'adresse les refuse en 429) au lieu de s'arrêter."""
    avec_node = shutil.which("deno") is None and shutil.which("node") is not None
    etat = {} if etat is None else etat
    repli = None
    try:
        import pc_cookies
        profils_ff = [str(p.parent) for p in pc_cookies.profils_firefox() if pc_cookies.connecte_youtube(p)]
    except Exception:
        profils_ff = []
    for nom, opts in strategies_ytdlp(avec_node, profils_ff):
        o = Outils({**cfg_pc, "yt_dlp_options": opts}, executer)
        try:
            sortie = o._lancer([cfg_pc["yt_dlp"], *opts, "-F", f"https://www.youtube.com/watch?v={video_id}"], 120)
        except (RuntimeError, subprocess.TimeoutExpired, OutilAbsent) as e:
            journal(f"  ÉCHEC  {nom} : {str(e)[:150]}")
            continue
        if not a_format_video(sortie):
            journal(f"  ÉCHEC  {nom} : aucun format vidéo listé")
            continue
        # 27/11 : la liste des formats peut passer alors que les SOUS-TITRES (autre point d'accès YouTube) répondent 429 : on les essaie aussi
        with tempfile.TemporaryDirectory() as tmp:
            try:
                o._lancer([cfg_pc["yt_dlp"], *opts, "--skip-download", "--write-auto-subs", "--sub-langs", cfg_pc.get("sous_titres_langues", "en.*,fr.*,ko.*,ja.*"),
                           "--sub-format", "vtt", "-o", f"{tmp}/t.%(ext)s", f"https://www.youtube.com/watch?v={video_id}"], 180)
            except (RuntimeError, subprocess.TimeoutExpired, OutilAbsent) as e:
                if est_429(e) or isinstance(e, subprocess.TimeoutExpired):
                    journal(f"  ÉCHEC  {nom} : formats lus, mais sous-titres refusés ({str(e)[:100]})")
                    if repli is None:
                        repli = (nom, opts)
                    continue
        journal(f"  RÉUSSI {nom}")
        etat["sous_titres"] = True
        return opts
    if repli:
        journal(f"  RÉUSSI {repli[0]} (vidéos et images seulement : sous-titres désactivés sur ce PC)")
        etat["sous_titres"] = False
        return repli[1]
    return None


def profils_chrome(local_state=None):
    """Profils Chrome du PC : [(dossier, nom, adresse Google)], lus dans « Local State » (Windows)."""
    ls = Path(local_state or Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "User Data" / "Local State")
    try:
        info = json.loads(ls.read_text(encoding="utf-8")).get("profile", {}).get("info_cache", {})
    except (OSError, ValueError):
        return []
    return [(d, v.get("name", ""), v.get("user_name", "")) for d, v in sorted(info.items())]


# --- texte des sous-titres ------------------------------------------------------------------

def vtt_vers_texte(vtt):
    """Texte brut d'un fichier .vtt : sans en-tête, horodatages ni balises, sans lignes répétées
    (les sous-titres automatiques répètent chaque ligne)."""
    lignes = []
    for l in vtt.splitlines():
        l = l.strip()
        if not l or l.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) or "-->" in l or l.isdigit():
            continue
        l = html.unescape(re.sub(r"<[^>]+>", "", l)).strip()
        if l and (not lignes or lignes[-1] != l):
            lignes.append(l)
    return "\n".join(lignes)


def duree_minutes(iso):
    """'PT1H2M3S' -> minutes (flottant) ; None si illisible."""
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return None
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 60 + mi + s / 60


def trouver_outil(nom):
    """Commande réelle d'un outil, ou None. Cherche dans le PATH ; sinon : yt-dlp via `python -m yt_dlp` (pip le met dans un dossier Scripts
    hors PATH) ; tesseract et ffmpeg aux emplacements habituels de Windows (winget / installateur : le PATH n'est pas toujours mis à jour)."""
    chemin = shutil.which(nom)
    if chemin:
        return [chemin]
    base = Path(nom).stem.lower()
    if base in ("yt-dlp", "yt_dlp"):
        import importlib.util
        return [sys.executable, "-m", "yt_dlp"] if importlib.util.find_spec("yt_dlp") else None
    if os.name == "nt":
        pf = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)")]
        local = os.environ.get("LOCALAPPDATA")
        candidats = []
        if base == "tesseract":
            candidats = [Path(p) / "Tesseract-OCR" / "tesseract.exe" for p in pf if p] + ([Path(local) / "Programs" / "Tesseract-OCR" / "tesseract.exe"] if local else [])
        elif base == "ffmpeg" and local:
            candidats = [Path(local) / "Microsoft" / "WinGet" / "Links" / "ffmpeg.exe", *sorted((Path(local) / "Microsoft" / "WinGet" / "Packages").glob("*FFmpeg*/**/bin/ffmpeg.exe"))]
        for c in candidats:
            if c.exists():
                return [str(c)]
    return None


def dossier_tessdata():
    """{TESSDATA_PREFIX: dossier utilisateur} si `0_demarrer.bat` y a installé les langues (kor, jpn) sans droits admin ; sinon {}."""
    base = os.environ.get("LOCALAPPDATA")
    if base:
        d = Path(base) / "ShadowLedger" / "tessdata"
        if (d / "eng.traineddata").exists() and (d / "kor.traineddata").exists():
            return {"TESSDATA_PREFIX": str(d)}
    return {}


class Outils:
    """Programmes externes. `executer` est injectable pour les tests."""

    def __init__(self, config_pc, executer=subprocess.run):
        self.cfg, self.executer = config_pc, executer
        self.horloge = time.monotonic
        self.date_limite = None        # horloge() au-delà de laquelle un 2e essai ffmpeg n'est plus tenté (fin du budget du passage)
        # v53 : cache local (vidéos + textes OCR) ; jamais avec des outils simulés (tests)
        self.cache = pc_cache.ouvrir(config_pc, RACINE) if executer is subprocess.run else None
        self.jeton = None              # 05/12 : plusieurs PC -> pc_reseau.Reseau.jeton_youtube (un seul PC appelle yt-dlp à la fois)
        self.journal = lambda m: None

    def _yt(self, args, timeout, signaler=True):
        """Appel yt-dlp « poli » (options du PC + `ytdlp_politesse`), sous le jeton YouTube du réseau s'il y en a un."""
        cmd = [self.cfg["yt_dlp"], *self.cfg.get("yt_dlp_options", []), *self.cfg.get("ytdlp_politesse", POLITESSE_DEFAUT), *args]
        if self.jeton is None:
            return self._lancer(cmd, timeout)
        with self.jeton(self.journal, signaler):
            return self._lancer(cmd, timeout)

    @contextlib.contextmanager
    def _battement(self, cmd, pas_s=None):
        """06/12 : un outil externe long (yt-dlp, ffmpeg, tesseract) écrit « … en cours depuis N min » au journal toutes les `pas_s`
        secondes (défaut 60), pour distinguer un écran lent d'un écran bloqué. Rien avec des outils simulés (tests)."""
        pas_s = pas_s or self.cfg.get("battement_s", 60)
        if self.executer is not subprocess.run or not pas_s:
            yield
            return
        fin, t0, nom = threading.Event(), time.monotonic(), Path(str(cmd[0])).stem
        def boucle():
            while not fin.wait(pas_s):
                try:
                    self.journal(f"  … {nom} en cours depuis {int((time.monotonic() - t0) // 60)} min")
                except Exception:
                    pass
        th = threading.Thread(target=boucle, daemon=True)
        th.start()
        try:
            yield
        finally:
            fin.set()

    def _lancer(self, cmd, timeout, env=None):
        if self.executer is subprocess.run:
            trouve = trouver_outil(cmd[0])
            if trouve is None:
                raise OutilAbsent(f"{cmd[0]} introuvable (à installer, voir pipeline/pc.py)")
            cmd = [*trouve, *cmd[1:]]
            if Path(cmd[0]).stem.lower() == "ffmpeg" and self.cfg.get("ffmpeg_threads"):       # PC faible : moins de threads (pc_local.json)
                cmd = [cmd[0], "-threads", str(self.cfg["ffmpeg_threads"]), *cmd[1:]]
        # UTF-8 explicite : sous Windows, text=True seul décode en cp1252 et abîme le coréen lu par tesseract
        executer = lancer_arbre if self.executer is subprocess.run else self.executer      # 09/12 : délai dépassé = arbre de processus tué
        with self._battement(cmd):
            r = executer(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                              timeout=timeout, **({"env": env} if env else {}))
        if r.returncode != 0:
            raise RuntimeError(f"{cmd[0]} code {r.returncode} : {message_erreur(r.stderr)}")
        return r.stdout

    def sous_titres(self, video_id, dossier):
        """Texte de tous les sous-titres trouvés (ko, ja, en, fr, zh), '' s'il n'y en a pas."""
        self._yt(["--sleep-subtitles", str(self.cfg.get("pause_sous_titres_s", 3)),
                  "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", self.cfg["sous_titres_langues"], "--sub-format", "vtt",
                  "-o", f"{dossier}/{video_id}.%(ext)s", f"https://www.youtube.com/watch?v={video_id}"], 300, signaler=False)
        return "\n".join(vtt_vers_texte(f.read_text(encoding="utf-8", errors="replace"))
                         for f in sorted(Path(dossier).glob(f"{video_id}.*.vtt")))

    def whisper(self, video_id, dossier):
        """Transcription locale (coûteuse) ; None si Whisper n'est pas configuré."""
        if not self.cfg.get("whisper_cmd"):
            return None
        audio = f"{dossier}/{video_id}.mp3"
        self._yt(["-x", "--audio-format", "mp3", "-o", f"{dossier}/{video_id}.%(ext)s", f"https://www.youtube.com/watch?v={video_id}"], 900)
        self._lancer([self.cfg["whisper_cmd"], audio, "--model", self.cfg.get("whisper_model", "small"),
                      "--output_format", "txt", "--output_dir", str(dossier)], 3600)
        txt = Path(dossier) / f"{video_id}.txt"
        return txt.read_text(encoding="utf-8", errors="replace") if txt.exists() else ""


    # --- tris 3-4 : images ---
    def telecharger(self, video_id, dossier):
        """Télécharge la vidéo (basse résolution, sans audio) dans `dossier` ; retourne le chemin du fichier."""
        cfg = self.cfg["images"]
        if self.cache:                 # v53 : déjà téléchargée (relecture, rotation, builds) -> aucune requête à YouTube
            deja = self.cache.video(video_id, cfg["format_video"])
            if deja and not getattr(self, "short_basse_def", False):      # 21/12 : Short gardé en 608x1080 : retéléchargé en 1080x1920
                return deja
        # 09/12 (DRrkqD-fOIw, 5 min 51 s, pc-boulot : 1800 s perdues, jeton YouTube tenu 30 min pour tous les PC) : délai proportionnel
        # à la durée (attribut `duree_min` posé par l'appelant), plafonné à 1800 s comme avant ; durée inconnue = 1800 s
        duree = getattr(self, "duree_min", None)
        delai = int(min(1800, max(600, 300 + 120 * duree))) if duree else 1800
        # 10/12 (3RSKjFxcjAo, ~8 min, pc-boulot : 1262 s écoulées, hfJrEy-6Ju4 : 756 s) : `--socket-timeout` ne coupe pas un flux vivant mais
        # étranglé (YouTube limite le débit, la connexion ne tombe jamais). `--throttled-rate` : sous ce débit, yt-dlp refait l'extraction
        # (nouvelle URL, non étranglée) ; `--http-chunk-size` : téléchargement par blocs de 10 Mo, contournement documenté de l'étranglement.
        # 21/12 : `height<=1080` donnait un Short 1080x1920 en 608x1080 (61 vidéos, chiffres de 8 px illisibles, jamais « sûres »). `-S res:1080` :
        # yt-dlp prend pour `res` le PLUS PETIT côté, donc 1080p dans les deux sens ; `format_video` reste la clé du cache.
        choix = ["-f", "bv*/b", "-S", cfg["tri_video"]] if cfg.get("tri_video") else ["-f", cfg["format_video"]]
        self._yt([*ANTI_ETRANGLEMENT, *choix, "-o", f"{dossier}/{video_id}.%(ext)s", f"https://www.youtube.com/watch?v={video_id}"], delai)
        fichiers = [f for f in Path(dossier).glob(f"{video_id}.*") if f.suffix not in (".vtt", ".part", ".txt", ".mp3")]
        if not fichiers:
            raise RuntimeError("vidéo non téléchargée")
        return self.cache.ranger_video(fichiers[0], video_id, cfg["format_video"]) if self.cache else fichiers[0]

    @staticmethod
    def _echelle(hauteur):
        """22/12 : `hauteur` = PETIT côté. `scale=-2:720` rendait un Short 1080x1920 en 405x720, illisible au tri 4 et au balayage."""
        h = int(hauteur)
        return f",scale='if(gt(iw,ih),-2,{h})':'if(gt(iw,ih),{h},-2)'"

    def images(self, chemin, segments, dossier, prefixe="f", hauteur=None):
        """Images PNG des segments (début, durée, pas) en secondes ; retourne [(t, chemin_png)]. `hauteur` : réduit les
        images à cette hauteur (tri 4 en 720p, SPEC v15) ; sinon résolution du fichier téléchargé (≤ 1080p)."""
        trouvees = []
        delai = self.cfg["images"].get("ffmpeg_delai_s", 300)
        for k, (debut, duree, pas) in enumerate(segments):
            cmd = [self.cfg["images"]["ffmpeg"], "-nostdin", "-v", "error", "-ss", str(debut), "-t", str(duree), "-i", str(chemin),
                   "-vf", (f"fps=1/{pas}" if float(pas).is_integer() and pas == int(pas) else f"fps={1 / pas:g}") + (self._echelle(hauteur) if hauteur else ""), "-q:v", "2", f"{dossier}/{prefixe}{k}_%04d.png"]
            # v52 (03/12, JtqU8nEU1mE : 1285 s décodés en entier, 2 × 300 s perdus) : long segment à pas large = images clés
            # seulement dès le 1er essai (une image toutes les ≥ 5 s : l'écart à t reste de quelques secondes) [À CONFIRMER]
            cle = duree > self.cfg["images"].get("ffmpeg_nokey_au_dela_s", 120) and pas >= 5
            if cle:
                cmd = [cmd[0], *cmd[1:4], "-skip_frame", "nokey", *cmd[4:]]
            try:
                self._lancer(cmd, delai)
            except subprocess.TimeoutExpired:      # essai du 14/11 : ffmpeg bloqué 900 s sur une vidéo ; une seule nouvelle tentative
                for f in Path(dossier).glob(f"{prefixe}{k}_*.png"):
                    f.unlink(missing_ok=True)
                if cle or (self.date_limite is not None and self.horloge() > self.date_limite):
                    raise                          # v52 : déjà en images clés, pas de 2e essai ; 23/11 : budget du passage épuisé, pas de 2e essai (138 min au lieu de 100)
                # 23/11 (gsMwZUzrekM, TrXpeT16Fwc : 300 s dépassés à chaque passage, 2 × 300 s perdus par vidéo) : le décodage
                # complet est trop lent ; le 2e essai ne décode que les images clés (`-skip_frame nokey`), t approché à qq s près [À CONFIRMER]
                self._lancer([cmd[0], *cmd[1:4], "-skip_frame", "nokey", *cmd[4:]], delai)
            trouvees += [(debut + i * pas, f) for i, f in enumerate(sorted(Path(dossier).glob(f"{prefixe}{k}_*.png")))]
        return trouvees

    def hauteurs(self, video_id):
        """Hauteurs (en pixels) des formats vidéo proposés par YouTube (`yt-dlp -F`), triées ; [] si illisible."""
        sortie = self._yt(["-F", f"https://www.youtube.com/watch?v={video_id}"], 120)
        return sorted({int(h) for _, h in re.findall(r"\b(\d{3,4})x(\d{3,4})\b", sortie)}, key=int)

    def _lancer_image(self, cmd, timeout=60):
        """ffmpeg sur UNE image : 60 s suffisent d'habitude (< 1 s). Si le PC est saturé (09/12, pc-perso 4 Go : 60 s dépassées sur un
        simple `scale`, vidéo ib33fX1kB_Q perdue pour tout le passage), un 2e essai à 3 × le délai plutôt que d'abandonner la vidéo."""
        try:
            return self._lancer(cmd, timeout)
        except subprocess.TimeoutExpired:
            self.journal(f"  ffmpeg > {timeout} s sur une image : 2e essai ({timeout * 3} s)")
            return self._lancer(cmd, timeout * 3)

    def reduire(self, png, largeur):
        """Copie réduite de l'image (largeur en pixels) pour le passage OCR rapide."""
        sortie = Path(png).with_name(Path(png).stem + "_p.png")
        self._lancer_image([self.cfg["images"]["ffmpeg"], "-nostdin", "-v", "error", "-y", "-i", str(png),
                            "-vf", f"scale={int(largeur)}:-2", str(sortie)])
        return sortie

    def recadrer(self, png, zone, echelle=3, seuil=None):
        """Zone de l'image (x, y, largeur, hauteur en fractions), agrandie et en gris ; avec `seuil` (0-255) : noir et blanc
        puis inversé (texte sombre sur fond clair), ce qui aide tesseract sur les chiffres clairs des écrans de jeu."""
        x, y, l, h = zone
        sortie = Path(png).with_name(Path(png).stem + "_z.png")
        filtre = f"crop=iw*{l}:ih*{h}:iw*{x}:ih*{y},scale=iw*{echelle}:-1,format=gray"
        if seuil:
            filtre += f",lutyuv=y='if(gt(val,{int(seuil)}),255,0)',negate"
        self._lancer_image([self.cfg["images"]["ffmpeg"], "-nostdin", "-v", "error", "-y", "-i", str(png), "-vf", filtre,
                            "-frames:v", "1", str(sortie)])
        return sortie

    def recadrer_px(self, png, x, y, largeur, hauteur, echelle=3, seuil=None, normaliser=False):
        """Zone en PIXELS (v40 : écran de palier du POC, positions relatives aux libellés lus), mêmes traitements que `recadrer`."""
        taille = self.dimensions(png)
        if taille:
            x, y = max(0, min(int(x), taille[0] - 2)), max(0, min(int(y), taille[1] - 2))
            largeur, hauteur = max(2, min(int(largeur), taille[0] - x)), max(2, min(int(hauteur), taille[1] - y))
        sortie = Path(png).with_name(Path(png).stem + "_zp.png")
        filtre = f"crop={int(largeur)}:{int(hauteur)}:{int(x)}:{int(y)},scale=iw*{echelle}:-1,format=gray"
        if normaliser:          # écran assombri (fenêtre de récompense) : étire le contraste avant le seuil
            filtre += ",normalize=smoothing=0"
        if seuil:
            filtre += f",lutyuv=y='if(gt(val,{int(seuil)}),255,0)',negate"
        self._lancer_image([self.cfg["images"]["ffmpeg"], "-nostdin", "-v", "error", "-y", "-i", str(png), "-vf", filtre,
                            "-frames:v", "1", str(sortie)])
        return sortie

    def boites(self, png, langues="eng", timeout=90):
        """Mots de l'image entière avec leurs boîtes : [(texte, gauche, haut, largeur, hauteur)] (tesseract `tsv`, mode clairsemé)."""
        cfg = self.cfg["images"]
        sortie = self._tesseract(png, [str(png), "stdout", "-l", langues, "--psm", "11", "tsv"], timeout)
        mots = []
        for ligne in sortie.splitlines()[1:]:
            c = ligne.split("\t")
            if len(c) >= 12 and c[11].strip():
                try:
                    mots.append((c[11].strip(), int(c[6]), int(c[7]), int(c[8]), int(c[9])))
                except ValueError:
                    continue
        return mots

    def empreinte(self, png):
        return hashlib.md5(Path(png).read_bytes()).hexdigest()

    def dimensions(self, png):
        """(largeur, hauteur) d'une image (PNG lue dans son en-tête, JPEG archivé via Pillow) ; None si illisible."""
        try:
            tete = Path(png).read_bytes()[:24]
            if tete[:8] == b"\x89PNG\r\n\x1a\n":
                return struct.unpack(">II", tete[16:24])
            from PIL import Image      # 24/12 : la relecture hors ligne du palier POC ne lisait aucun JPEG archivé
            with Image.open(png) as im:
                return im.size
        except (ImportError, OSError, struct.error):
            return None

    def ocr(self, png, langues=None, psm=6, timeout=120, extra=None):
        """Texte de l'image entière (tesseract). OMP_THREAD_LIMIT=1 : sous Windows, le multithread d'OpenMP ralentit
        beaucoup tesseract. Les recadrages par zone sont [EN ATTENTE]."""
        cfg = self.cfg["images"]
        return self._tesseract(png, [str(png), "stdout", "-l", langues or cfg["ocr_langues"], "--psm", str(psm), *(extra or [])], timeout)

    _langues_installees = None

    def langues_installees(self):
        """06/12 : langues de tesseract installées sur ce PC (`--list-langs`, lu une fois), ou None si inconnu (outils simulés, erreur)."""
        if self.executer is not subprocess.run:
            return None
        if self._langues_installees is None:
            try:
                sortie = self._lancer([self.cfg["images"]["tesseract"], "--list-langs"], 30, env={**os.environ, **dossier_tessdata()})
                self._langues_installees = {l.strip() for l in sortie.splitlines()[1:] if l.strip()} or set()
            except Exception:
                self._langues_installees = set()
        return self._langues_installees or None

    def langues_absentes(self, langues):
        """Langues de `langues` (« eng+rus ») non installées sur ce PC ; [] si tout est là ou si la liste est inconnue."""
        inst = self.langues_installees()
        return [l for l in (langues or "").split("+") if l and inst and l not in inst]

    def _tesseract(self, png, args, timeout):
        """tesseract sur `png` ; v53 : texte repris du cache si cette image exacte (octets) a déjà été lue avec les mêmes options.
        06/12 : une langue absente de ce PC (ex. `rus` avant `0_demarrer.bat`) est retirée de `-l` : sinon tesseract échoue sur chaque image."""
        if "-l" in args:
            i = args.index("-l") + 1
            absentes = self.langues_absentes(args[i])
            if absentes:
                args = [*args[:i], "+".join(l for l in args[i].split("+") if l not in absentes) or "eng", *args[i + 1:]]
        cle = None
        if self.cache:
            try:
                cle = self.cache.cle_ocr(png, self.cfg["images"]["tesseract"], *args[1:])
                deja = self.cache.texte(cle)
                if deja is not None:
                    return deja
            except OSError:
                cle = None
        try:
            texte = self._lancer([self.cfg["images"]["tesseract"], *args], timeout, env={**os.environ, "OMP_THREAD_LIMIT": "1", **dossier_tessdata()}) or ""
        except subprocess.TimeoutExpired:
            raise OcrTropLent(f"tesseract > {timeout} s")
        if cle:
            self.cache.ranger_texte(cle, texte)
        return texte


# --- git ------------------------------------------------------------------------------------

class Git:
    """git avec délai maximal (jamais de fenêtre bloquée) et sans question au clavier. Les fichiers JSON de data/ sont
    vérifiés avant tout commit : un fichier abîmé (marqueurs de conflit, coupure) n'entre jamais dans l'historique."""
    DELAI_S = 180
    ATTENTES_RESEAU_S = (30, 90, 180)       # v28 : réseau coupé au `pull` -> 3 nouvelles tentatives (30 s, 90 s, 3 min) avant d'abandonner

    def __init__(self, racine=RACINE, delai_s=None, dormir=time.sleep):
        self.racine = racine
        self.delai_s = delai_s or self.DELAI_S
        self.dormir = dormir

    identite_verifiee = False

    def assurer_identite(self):
        """Identité git locale au dépôt (jamais --global, jamais l'adresse d'Alexis) si aucune n'est définie : nom = `pc_nom`
        de pc_local.json (sinon le nom de la machine), adresse noreply générique. Ne remplace jamais une identité existante
        (ex. PC perso). Corrige « Please tell me who you are » sur le PC lycée. Retourne ce qui a été posé (dict) ou {}."""
        if self.identite_verifiee:
            return {}
        self.identite_verifiee = True
        posees = {}
        try:
            nom_pc = json.loads(Path(CONFIG_PC_LOCALE).read_text(encoding="utf-8-sig")).get("pc_nom")
        except (OSError, ValueError, AttributeError):
            nom_pc = None
        nom_pc = re.sub(r"[^a-z0-9-]", "-", (nom_pc or os.environ.get("COMPUTERNAME") or "pc").lower()).strip("-") or "pc"
        for cle, defaut in (("user.name", nom_pc), ("user.email", f"{nom_pc}@users.noreply.github.com")):
            try:
                r = subprocess.run(["git", "config", cle], cwd=self.racine, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   stdin=subprocess.DEVNULL, timeout=30)
                if (r.stdout or "").strip():
                    continue
                subprocess.run(["git", "config", "--local", cle, defaut], cwd=self.racine, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               stdin=subprocess.DEVNULL, timeout=30, check=True)
                posees[cle] = defaut
            except (OSError, subprocess.SubprocessError):
                pass
        return posees

    def _run(self, *args):
        if args and args[0] in ("commit", "merge", "pull", "rebase"):
            self.assurer_identite()
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"}
        try:
            r = subprocess.run(["git", *args], cwd=self.racine, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               stdin=subprocess.DEVNULL, timeout=self.delai_s, env=env)
        except subprocess.TimeoutExpired:
            raise GitErreur(f"git {args[0]} : sans réponse après {self.delai_s} s (réseau ?)") from None
        if r.returncode != 0:
            sortie = (r.stderr or r.stdout or "").strip()
            if len(sortie) > 400:                    # garder le début (la cause) et la fin, pas seulement la fin
                sortie = sortie[:200] + " […] " + sortie[-200:]
            raise GitErreur(f"git {args[0]} : {sortie}")
        return r.stdout or ""   # Windows : stdout peut être None si le décodage échoue

    def verifier_json(self):
        """Lève GitErreur en nommant les fichiers data/**/*.json illisibles de l'arbre de travail."""
        mauvais = []
        for f in sorted((Path(self.racine) / "data").rglob("*.json")):
            try:
                lire_json(f)
            except JsonAbime as e:
                mauvais.append(str(e))
            except OSError:
                pass
        if mauvais:
            raise GitErreur("JSON abîmé, rien n'est commité : " + " | ".join(mauvais[:5]))

    conflit_resolu = False          # v26 : un conflit sur data/ a été résolu automatiquement pendant ce passage (noté dans le rapport)

    exports_deplaces = ()           # v33 : fichiers d'`exports/` du PC mis de côté dans `exports/_local/` pendant ce passage

    def _liberer_exports(self):
        """v33 : fichiers NON suivis de `exports/` (Excel / PowerPoint régénérables) que `origin/main` contient aussi : DÉPLACÉS dans
        `exports/_local/` (ignoré par git) avant le pull / la fusion, sinon git refuse (« untracked working tree files would be
        overwritten », passage du 17/11). Rien n'est supprimé. Noté dans le bloc du passage (`exports_deplaces`). Retourne les
        fichiers déplacés (chemins d'origine)."""
        try:
            self._run("fetch", "origin", "main")
            locaux = [f for f in self._run("ls-files", "--others", "--exclude-standard", "exports").splitlines() if f.strip()]
            distants = set(self._run("ls-tree", "-r", "--name-only", "origin/main", "--", "exports").splitlines())
        except GitErreur:
            return []                                   # réseau coupé : le pull échouera de lui-même
        racine, deplaces = Path(self.racine), []
        if any(f in distants for f in locaux):
            try:        # ignoré par git même avant que le `.gitignore` du dépôt n'arrive sur le PC
                excl = racine / ".git/info/exclude"
                if "exports/_local/" not in (excl.read_text(encoding="utf-8") if excl.exists() else ""):
                    excl.parent.mkdir(parents=True, exist_ok=True)
                    with excl.open("a", encoding="utf-8") as fh:
                        fh.write("\nexports/_local/\n")
            except OSError:
                pass
        for f in locaux:
            if f in distants and not f.startswith("exports/_local/"):
                cible = racine / "exports/_local" / Path(f).relative_to("exports")
                if cible.exists():
                    cible = cible.with_name(f"{cible.stem}.{int(time.time())}{cible.suffix}")
                cible.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(racine / f), str(cible))
                deplaces.append(f)
        # v57 (07/12, pc-boulot) : fichiers SUIVIS d'`exports/` modifiés ou supprimés par le PC (PowerPoint régénérés par les builds
        # auto) : `pull --rebase` refusait (« unstaged changes ») et chaque passage s'arrêtait. Version du PC copiée dans
        # `exports/_local/`, puis fichier remis à la version du dépôt (le PC ne pousse jamais `exports/`).
        try:
            modifies = [f for f in self._run("diff", "--name-only", "HEAD", "--", "exports").splitlines()
                        if f.strip() and not f.startswith("exports/_local/")]
        except GitErreur:
            modifies = []
        for f in modifies:
            source = racine / f
            if source.exists():
                cible = racine / "exports/_local" / Path(f).relative_to("exports")
                if cible.exists():
                    cible = cible.with_name(f"{cible.stem}.{int(time.time())}{cible.suffix}")
                cible.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(source), str(cible))
                deplaces.append(f)
        if modifies:
            self._ignorer_local()
            self._run("checkout", "HEAD", "--", *modifies)
        self.exports_deplaces = tuple(self.exports_deplaces) + tuple(deplaces)
        return deplaces

    def _ignorer_local(self):
        try:
            excl = Path(self.racine) / ".git/info/exclude"
            if "exports/_local/" not in (excl.read_text(encoding="utf-8") if excl.exists() else ""):
                excl.parent.mkdir(parents=True, exist_ok=True)
                with excl.open("a", encoding="utf-8") as fh:
                    fh.write("\nexports/_local/\n")
        except OSError:
            pass

    def _rebase(self):
        """pull --rebase ; en cas d'échec, le rebase est abandonné (pas d'état « rebase en cours » qui bloque la suite), puis
        le conflit sur data/ est résolu automatiquement (`_resoudre_conflit`) : version distante pour les fichiers du passage
        GitHub, version du PC pour les tris 3-4. Une seule tentative ; si elle échoue, GitErreur."""
        self._liberer_exports()
        essai = 0
        while True:
            try:
                self._run("pull", "--rebase", "origin", "main")
                return
            except GitErreur as e:
                try:
                    self._run("rebase", "--abort")
                except GitErreur:
                    pass
                if not self._est_reseau(e):
                    self._resoudre_conflit(e)
                    return
                if essai >= len(self.ATTENTES_RESEAU_S):
                    raise                                      # pas un conflit : réseau toujours coupé
                self.dormir(self.ATTENTES_RESEAU_S[essai])
                essai += 1

    @staticmethod
    def _est_reseau(e):
        t = str(e).lower()
        return "network" in t or "resolve host" in t or "sans réponse" in t or "unable to access" in t

    def _resoudre_conflit(self, erreur):
        """Fusion (pas de rebase) avec `-X theirs` (= la version distante l'emporte sur les conflits de texte), puis, pour les
        fichiers modifiés par le PC : tris 3-4 (`PROPRES_PC`) = version du PC ; `processed.json` et `_lectures.json` = fusion
        par vidéo (`fusion_pc`) ; le reste (classements, vidéos, rapport GitHub…) reste distant : le passage le recalcule."""
        locale = self._run("rev-parse", "HEAD").strip()
        try:
            self._run("fetch", "origin", "main")
            self._liberer_exports()
            base = self._run("merge-base", locale, "origin/main").strip()
            changes = [c for c in self._run("diff", "--name-only", base, locale).splitlines() if c.strip()]
            self._run("merge", "-X", "theirs", "--no-edit", "-m", "données: conflit git résolu automatiquement (PC)", "origin/main")
        except GitErreur as e2:
            try:
                self._run("merge", "--abort")
            except GitErreur:
                pass
            raise GitErreur(f"conflit git non résolu : {str(erreur)[:200]} | {e2}") from e2
        racine = Path(self.racine)
        for chemin in changes:
            cible = racine / chemin
            if fusion_pc.est_propre_pc(chemin):
                self._run("checkout", locale, "--", chemin)
            elif fusion_pc.fusion_json(chemin):
                try:
                    distant = json.loads(self._run("show", f"origin/main:{chemin}"))
                except (GitErreur, ValueError, TypeError):
                    distant = None
                try:
                    local = json.loads(self._run("show", f"{locale}:{chemin}"))
                except (GitErreur, ValueError, TypeError):
                    continue
                fusion = fusion_pc.fusionner(chemin, distant, local)
                if fusion is not None:
                    cible.write_text(json.dumps(fusion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.verifier_json()
        self._run("add", "data")
        if self._a_commiter():                  # v57 : seulement s'il y a quelque chose d'indexé (arbre sale hors data/ : pas de commit à vide)
            self._run("commit", "-m", "données: conflit git résolu automatiquement (PC)")
        self.conflit_resolu = True

    def _a_commiter(self):
        """Vrai si l'index contient des changements (ou si une fusion attend son commit)."""
        if (Path(self.racine) / ".git" / "MERGE_HEAD").exists():
            return True
        return bool(self._run("diff", "--cached", "--name-only").strip())

    def _index_change(self, *chemins):
        """Vrai si `git add` a réellement indexé un changement sous ces chemins. `status --porcelain` ne convient pas : sous Windows
        (fins de ligne, dates) il liste des fichiers « modifiés » que `add` n'indexe pas, puis `commit` échoue (« nothing added to commit »,
        échecs du 07/12 sur le pc perso)."""
        return bool(self._run("diff", "--cached", "--name-only", "--", *chemins).strip())

    def tirer(self):
        # Reprise après un arrêt du PC / un plantage : les lectures du passage interrompu sont dans data/ (écrites après
        # chaque vidéo) mais pas encore commitées ; on les commite d'abord, sinon `pull --rebase` refuserait de tourner.
        self.verifier_json()
        self._run("add", "data")
        if self._index_change("data"):
            self._run("commit", "-m", "données: reprise après interruption du passage PC")
        try:
            self._rebase()
        except GitErreur as e:
            if "overwritten" in str(e) or "unstaged" in str(e) or "uncommitted" in str(e):
                raise GitErreur(f"{e}\nModifications locales dans data/ (essais avec --no-git ?) : lancer « git checkout -- data » "
                                "puis relancer.") from e
            raise

    def pousser_chemin(self, message, chemin):
        """Diagnostic (docs/essais/ocr) : commit d'un seul chemin, poussé sur une branche `claude/essai-pc-<horodatage>` (le
        workflow de fusion automatique la verse dans `main`), puis commit défait localement et fichiers retirés de l'arbre
        de travail. Aucun `pull` ni `rebase` : les résultats d'essai (`data/` modifié par `--no-git`) ne créent jamais de
        conflit. Le contenu arrive dans `main` ; le prochain `git pull` le récupère."""
        self._run("add", "--sparse", chemin)      # 24/12 : renfort allégé (images hors de son arbre)
        if not self._index_change(chemin):
            return False
        self._run("commit", "-m", message, "--", chemin)
        branche = "claude/essai-pc-" + maintenant().strftime("%Y%m%d-%H%M%S")
        try:
            self._run("push", "origin", f"HEAD:refs/heads/{branche}")
        finally:                                    # le commit local est défait quoi qu'il arrive
            self._run("reset", "--mixed", "HEAD~1")
            self._run("clean", "-fdq", "--", chemin)
            try:
                self._run("checkout", "--", chemin)
            except GitErreur:                       # chemin nouveau (absent de HEAD) : rien à restaurer
                pass
        return True

    def pousser(self, message):
        self.verifier_json()
        chemins = ["data"]
        if (Path(self.racine) / "docs" / "essais" / "ocr" / "fin").exists():
            chemins.append("docs/essais/ocr/fin")                        # 23/12 : planches de fin des vidéos non sûres
        if (Path(self.racine) / "docs" / "essais" / "ocr" / "libelles_inconnus").exists():
            chemins.append("docs/essais/ocr/libelles_inconnus")          # v24 : écrans de score à libellés inconnus
        if (Path(self.racine) / "docs" / "essais" / "composition" / "auto").exists():
            chemins.append("docs/essais/composition/auto")               # v33 : images de composition extraites (zones à définir)
        self._run("add", "--sparse", *chemins)
        if not self._index_change(*chemins):
            if self.conflit_resolu:                      # v26 : fusion locale (conflit résolu) pas encore poussée
                self._pousser_main()
                return True
            return False
        self._run("commit", "-m", message)
        self._rebase()                                   # une seule tentative ; conflit -> GitErreur (rebase abandonné)
        self._pousser_main()
        return True

    PUSH_REJETS = 4                                      # 08/12 : tentatives de push si main a avancé entre le pull et le push

    def _pousser_main(self):
        """Push vers main ; si main a avancé entre le `pull --rebase` et le push (course avec les autres PC ou le workflow
        « classement après lectures », qui pousse toutes les quelques minutes : rejet non-fast-forward), on refait pull + push
        au lieu d'abandonner jusqu'à la fin du passage."""
        for essai in range(self.PUSH_REJETS):
            try:
                self._run("push", "origin", "HEAD:main")
                return
            except GitErreur as e:
                t = str(e).lower()
                rejete = "non-fast-forward" in t or "fetch first" in t or "rejected" in t or "failed to push" in t
                if not rejete or essai == self.PUSH_REJETS - 1:
                    raise
                self.dormir(2 + 3 * essai)
                self._rebase()


# --- traitement -----------------------------------------------------------------------------

def fusionner_lectures(lectures, nouvelles):
    """Ajoute les lectures issues des sous-titres sans doubler une lecture existante de la même
    vidéo et du même mode : l'écart est alors noté (idempotent)."""
    for n in nouvelles:
        exist = next((l for l in lectures if l["video_id"] == n["video_id"] and l["mode"] == n["mode"]), None)
        if exist is None:
            lectures.append(n)
        elif exist["score"] != n["score"]:
            note = f"sous-titres : {n['notes'][0].split(' : ', 1)[-1]}"
            if note not in exist["notes"]:
                exist["notes"].append(note)
    return lectures


def traiter_video(vid, meta, outils, config, lectures, whisper_actif, jour):
    """Sous-titres puis (si rien) Whisper. Retourne (lectures, état, avertissement|None)."""
    cfg = config["pc"]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            texte = outils.sous_titres(vid, tmp)
            etat = "fait" if texte.strip() else "absent"
            if etat == "absent" and whisper_actif and not any(l["video_id"] == vid and l["score"] is not None for l in lectures):
                minutes = duree_minutes(meta.get("duration"))
                if minutes is not None and minutes <= cfg["whisper_max_minutes"]:
                    texte = outils.whisper(vid, tmp) or ""
                    etat = "fait" if texte.strip() else "absent"
        except OutilAbsent:
            raise
        except pc_reseau.YoutubeOccupe as e:      # 05/12 : un autre PC tient le jeton YouTube (ou anti-bot signalé) : rien n'est marqué
            return lectures, "occupe", f"{vid} : {e} ; sous-titres reportés au prochain passage"
        except Exception as e:  # une vidéo en erreur ne bloque pas les autres
            if est_429(e):  # YouTube limite le débit : vidéo reportée au prochain passage (rien n'est marqué)
                return lectures, "reporte", f"{vid} : 429 / anti-bot YouTube ({nature_blocage(e)}), reportée au prochain passage"
            return lectures, "erreur", f"{vid} : {e}"
    if texte.strip():
        nouvelles, _ = lectures_texte(meta, [("sous-titres", texte)], config)
        lectures = fusionner_lectures(lectures, nouvelles)
    return lectures, etat, None


SOURCES_ECRAN = ("miniature", "debut-fin", "video-complete", "record")
SOURCES_TEXTE = ("titre", "description", "sous-titres")


def segments_tri(tri, duree_s, cfg):
    """SPEC §3 : tri 3 = 10 premières secondes + 30 dernières, 1 image / 2 s ; tri 4 = vidéo entière, 1 image / 10 s.
    Retourne [(début, durée, pas)] en secondes (fusionnés si les deux segments du tri 3 se touchent)."""
    if tri == 4:
        return [(0, int(duree_s), cfg["tri4_pas_s"])]
    debut, fin, pas = cfg["tri3_debut_s"], cfg["tri3_fin_s"], cfg["tri3_pas_s"]
    if duree_s <= debut + fin:
        return [(0, int(duree_s), pas)]
    return [(0, debut, pas), (int(duree_s - fin), fin, pas)]


def est_texte(l):
    """Lecture issue d'un texte : titre, description, sous-titres, ou texte OCR de la miniature (v34 : `detail.texte_miniature`)."""
    return l["score_source"] in SOURCES_TEXTE or bool((l.get("detail") or {}).get("texte_miniature"))


def _est_ecran(l):
    """Lecture issue d'une image : écran reconnu, ou HUD de combat (sans score ni source depuis la v13). Le texte lu sur la miniature
    (v34) n'est PAS un écran."""
    return (l["score_source"] in SOURCES_ECRAN and not est_texte(l)) or (l.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")



def fusionner_ecrans(lectures, vid, nouvelles, config=None, duree_s=None):
    """Les lectures d'écran de la vidéo remplacent ses lectures de texte pour les mêmes modes (le score lu à
    l'écran vaut mieux que celui du titre) ; une même image lue plusieurs fois ne compte qu'une fois.
    v12 : le HUD GB (lectures sans score) ne remplace rien ; ses lectures sont regroupées par run
    (`ocr_ecrans.regrouper_hud`). Les lectures de l'écran Results sont regroupées en écrans, la plus complète est
    gardée et contrôlée (`ocr_ecrans.fusionner_results`)."""
    nouvelles = pc_fin.rejeter_incoherents(nouvelles, lectures, vid, config)       # v55 : RC incohérent retiré du vote (jamais corrigé)
    modes = {l["mode"] for l in nouvelles if l.get("score") is not None and not chrono_bot.echec_controle_bot(l)
             and not (l.get("detail") or {}).get("borne_basse") and not (l.get("detail") or {}).get("sans_score")}     # v35 : un écran BOT en échec de contrôle ne remplace rien ; v36 : ni une borne basse (phases incomplètes)
    reste = [l for l in lectures if not (l["video_id"] == vid and l["mode"] in modes and est_texte(l))]
    ecran = [l for l in reste + nouvelles if l["video_id"] == vid and _est_ecran(l)]
    # v29 : contexte de l'exception « RC lu sur la dernière image » (SPEC §3.1) : RC du titre / de la description et durée de la
    # vidéo, gardés dans `detail` des lectures Results (les lectures de texte disparaissent à la fusion, la durée n'est pas relue)
    rc_texte = sorted({v for l in lectures if l["video_id"] == vid and l["mode"] == "gb" and l.get("score") is not None
                       and l["score_source"] in ("titre", "description") for v in tri1.rc_candidats_texte(l)})      # v56 : + « autres candidats » (2 runs)
    degats_texte = sorted({l["damage"] for l in lectures if l["video_id"] == vid and l["mode"] == "gb" and l.get("damage")
                           and l["score_source"] in ("titre", "description")})      # v56 : dégâts arrondis du texte (corroboration du Final Score)
    for l in ecran:
        if _est_results_gb(l):
            if degats_texte:
                l["detail"]["degats_texte"] = sorted(set(l["detail"].get("degats_texte") or []) | set(degats_texte))
            if rc_texte:
                l["detail"]["rc_texte"] = sorted(set(l["detail"].get("rc_texte") or []) | set(rc_texte))
            if duree_s:
                l["detail"]["duree_video_s"] = int(duree_s)
    autres = [l for l in reste if not (l["video_id"] == vid and _est_ecran(l))]
    ecran = ocr_ecrans.fusionner_results(ocr_ecrans.regrouper_hud(ecran, config), config)
    ecran = ocr_ecrans.dedoublonner_lectures(ecran)
    # v18 : l'écran contrôlé prime sur le titre ; si la valeur du titre diffère, note `écart titre/écran : titre <valeur>`
    titres = {}
    for l in lectures:
        if l["video_id"] == vid and l["mode"] in modes and est_texte(l) and l.get("score") is not None:
            titres.setdefault(l["mode"], []).append(l["score"])
    for mode, valeurs in titres.items():
        lus = [l for l in ecran if l["mode"] == mode and l.get("score") is not None]
        if mode == "poc" or not lus or (mode == "gb" and len(lus) != 1) or any(l["score"] in valeurs for l in lus):
            continue
        for l in lus:
            if l["confidence"] == "sur" and not any(n.startswith("écart titre/écran") for n in l["notes"]):
                l["notes"].append(f"écart titre/écran : titre {valeurs[0]}")
    _lever_alerte_reset(ecran, config)
    # v35 : écran BOT en échec de contrôle = jamais un score (`detail.sans_score`), gardé avec sa note ; les lectures de texte de la vidéo restent
    texte_bot = [l for l in lectures if l["video_id"] == vid and l["mode"] == "bot" and est_texte(l)]
    chrono_bot.appliquer_echecs_ecran(ecran + texte_bot)
    chrono_bot.appliquer_phases_incompletes(ecran, config)      # v36 : phases incomplètes sans Play Time = borne basse (`detail.sans_score`), jamais un score
    valides = [l for l in ecran if l["mode"] == "bot" and l.get("score") is not None and not (l.get("detail") or {}).get("sans_score")]
    restaurer = [] if valides else [l for l in texte_bot if not any(l is x for x in autres)]
    # v39 §2 : GB, un Rage Count en conflit de lecture n'est JAMAIS un score (comme l'écran BOT en échec, v35) : écran sans score, gardé avec ses
    # notes ; le score du texte reste, note `écran en conflit : RC lu N`
    conflits_gb = [l for l in ecran if l["mode"] == "gb" and l.get("score") is not None and l["score_source"] in SOURCES_RESULTATS
                   and "conflit de lecture : rage_count" in l["notes"]]
    for l in conflits_gb:
        l.setdefault("detail", {})["sans_score"] = True
    valides_gb = [l for l in ecran if l["mode"] == "gb" and l.get("score") is not None and l["score_source"] in SOURCES_RESULTATS
                  and not (l.get("detail") or {}).get("sans_score")]
    if conflits_gb and not valides_gb:
        rc = conflits_gb[0]["score"]
        for x in [l for l in lectures if l["video_id"] == vid and l["mode"] == "gb" and est_texte(l) and l.get("score") is not None]:
            if not any(x is y for y in autres + restaurer):
                restaurer.append(x)
            note = f"écran en conflit : RC lu {rc}"
            x["notes"][:] = [n for n in x["notes"] if not n.startswith("écran en conflit : RC lu")] + [note]
    return autres + restaurer + ecran


def _lever_alerte_reset(ecran, config):
    """v22 : un Personal Record dont `Time Left in Season` confirme la bonne semaine (v15/v17) lève l'alerte
    « publiée juste après le reset » sur toutes les lectures d'écran de la même vidéo (awb-GlVIa7Q)."""
    marges = classement.gb.tolerances((config or {}).get("gb"))
    leve = set()
    for l in ecran:
        tl = (l.get("detail") or {}).get("time_left")
        if l.get("score_source") == "record" and tl and l.get("published_at"):
            fin = classement.bornes(classement.id_semaine(classement.parse_iso(l["published_at"])))[1]
            if classement.gb.saison_precedente(tl, l["published_at"], fin, marges) is False:
                leve.add(l["video_id"])
    for l in ecran:
        if l["video_id"] in leve:
            l["notes"][:] = [n for n in l["notes"] if not n.startswith("publiée juste après le reset")]


def suffisant(lectures, vid, modes):
    """Le tri 3 suffit : BOT et HOTM = 1 lecture sûre ; POC et GB = 2 runs sûres (2 groupes / équipes). v30 : le Personal Record du GB
    ne classe plus de run (`score_source: record`) : il ne compte pas, la vidéo continue ses tris jusqu'à un écran Results."""
    sures = [l for l in lectures if l["video_id"] == vid and l["confidence"] == "sur" and l.get("score_source") != "record"]
    if not modes:
        return False
    return all(len([l for l in sures if l["mode"] == m]) >= (2 if m in ("poc", "gb") else 1) for m in modes)



def traiter_images(vid, meta, outils, config, lectures, pc, jour, journal=lambda m: None, ocr_debug=None,
                   horloge=time.monotonic, apres=None):
    """Tri 3, puis tri 4 si le tri 3 ne suffit pas. Retourne (lectures, avertissement | None, reporte).
    Par image : doublon exact ignoré ; tri 3 = OCR complet de toutes les images ; tri 4 = OCR rapide (image réduite,
    `psm` clairsemé) puis complet seulement si le texte ressemble à un écran RESULT ; image trop lente = ignorée.
    v11 : HUD GB avec chrono ≤ 15 s -> recherche de l'écran `Results` dans les 30 s suivantes (1 image/s).
    Budget de temps par vidéo (`budget_video_min`) : dépassé, la vidéo reste « partielle » et est reprise au passage
    suivant (`essais_max` fois, puis considérée faite).
    v33 : `apres(chemin, tmp)` est appelée une fois les tris faits, sur la vidéo DÉJÀ téléchargée (relevé de rotation, SPEC_ROTATION §1)."""
    cfg = config["pc"]["images"]
    ARCHIVE_RESULTATS.discard(vid)       # état propre à chaque lecture (variable de module)
    if vid in diagnostic_auto_ids(config) and ocr_debug is None:      # v54 : diagnostic automatique (images + textes publiés après le passage)
        ocr_debug = DOSSIER_DIAG
        GARDER_VIDE.add(vid)
    elif ocr_debug is None and archive_results_actif(config):     # 10/12 : écrans Results GB de TOUTE vidéo archivés (relecture hors ligne possible)
        ocr_debug = DOSSIER_DIAG
        ARCHIVE_RESULTATS.add(vid)
    minutes = duree_minutes(meta.get("duration"))
    # v37 §3 : décision sur l'image pour une vidéo marquée hors sujet ou longue, SANS score dans le texte (jamais si un écran de jeu a déjà été vu)
    sans_texte = not tri1.score_dans_le_texte(lectures, vid)
    forcer = bool(pc.get("forcer_tri4"))          # v40 §8 : tri 4 complet demandé (vidéo longue) : ni limite de durée ni décision « actualités »
    longue = minutes is not None and minutes > cfg["max_minutes"] and not forcer
    decision = sans_texte and not pc.get("ecran_jeu") and not forcer and (longue or tri1.mot_hors_sujet(meta.get("title"), config) is not None)
    if minutes is None or (longue and not (decision and minutes <= cfg.get("decision_max_minutes", 240))):
        return lectures, f"{vid} : durée {meta.get('duration')} hors limite ({cfg['max_minutes']} min), images non traitées", False
    langs = langues_ocr(meta, cfg)
    absentes = outils.langues_absentes(langs) if hasattr(outils, "langues_absentes") else []
    if absentes:                       # 06/12 : ex. vidéo russe et `rus` pas encore installé sur ce PC (outils-pc\0_demarrer.bat)
        pc["ocr_absentes"] = absentes
        journal(f"  langue OCR {'+'.join(absentes)} absente de ce PC : lancer outils-pc\\0_demarrer.bat (lecture sans elle)")
    else:
        pc.pop("ocr_absentes", None)
    fin = horloge() + cfg.get("budget_video_min", 15) * 60
    seuil_fin = config.get("gb", {}).get("chrono_fin_s", 15)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            # diagnostic : résolutions proposées par YouTube (`yt-dlp -F`). 05/12 (qXP0zbsJjxw, pc-lycee) : sonde sautée si déjà
            # connue (une requête YouTube de moins) ; un anti-bot sur la sonde arrête la vidéo comme au téléchargement (plus « avalé »)
            if ocr_debug and vid not in ARCHIVE_RESULTATS and not pc.get("hauteurs"):
                try:
                    pc["hauteurs"] = outils.hauteurs(vid)
                    journal(f"  formats disponibles : {', '.join(str(h) + 'p' for h in pc['hauteurs']) or 'inconnus'}")
                except (OutilAbsent, pc_reseau.YoutubeOccupe):
                    raise
                except Exception as e:
                    if est_429(e):
                        raise
                    journal(f"  formats non lus : {e}")
            journal("  téléchargement…")
            t_dl = horloge()
            outils.duree_min = minutes
            taille = pc.get("image_taille") or [0, 0]
            outils.short_basse_def = taille[0] < taille[1] and taille[0] < 1080
            if outils.short_basse_def:
                pc.pop("image_taille", None)
            try:
                chemin = outils.telecharger(vid, tmp)
                fin = horloge() + cfg.get("budget_video_min", 15) * 60      # 26/12 : l'attente du jeton YouTube ne mange pas le budget OCR
            finally:
                outils.duree_min, outils.short_basse_def = None, False
            if decision:                              # v37.1 : durée réelle du téléchargement d'une vidéo décidée au tri 3 (bloc du rapport)
                pc["decision_tri3"] = {"video_min": round(minutes, 1), "telechargement_s": int(horloge() - t_dl)}
            for tri in (3, 4):
                if pc.get(f"tri{tri}") == "fait":
                    continue
                source = "debut-fin" if tri == 3 else "video-complete"
                nouvelles, st, complet, vus, detectes = [], {"images": 0, "doublons": 0, "candidates": 0, "lentes": 0}, True, {}, []
                jeu_vu = ressemble = False
                t0 = horloge()
                hauteur = cfg.get("tri4_hauteur", 720) if tri == 4 else None      # v15 : tri 3 et Results en 1080p, tri 4 en 720p
                for t, png in outils.images(chemin, segments_tri(tri, minutes * 60, cfg), tmp, hauteur=hauteur):
                    if horloge() > fin:
                        complet = False
                        break
                    st["images"] += 1
                    if "image_taille" not in pc:
                        taille = outils.dimensions(png)
                        if taille:
                            pc["image_taille"] = list(taille)
                            journal(f"  image lue : {taille[0]}x{taille[1]}")
                    h = outils.empreinte(png)
                    if h in vus:
                        st["doublons"] += 1
                        texte, zones = vus[h]
                    else:
                        inconnus = instants_inconnus(pc)
                        texte = _ocr_image(outils, png, langs, cfg, st, complet=(tri == 3 and cfg.get("tri3_ocr_complet", True)),
                                           collecte=len(inconnus) < libelles_inconnus.MAX_PAR_VIDEO)
                        type_img = ocr_ecrans.detecter(texte)
                        if libelles_inconnus.a_garder(texte, type_img, inconnus) and libelles_inconnus.espace(t, inconnus):
                            libelles_inconnus.garder(RACINE, vid, t, texte, png)      # v24 : libellé d'une langue inconnue
                            inconnus.append(t)
                            journal(f"  écran de score sans libellé reconnu gardé à t={t} s (docs/essais/ocr/libelles_inconnus)")
                        zones = lire_zones_results(outils, png, config, type_img, texte, langs) if type_img in ZONES_TYPES else None
                        if type_img == "poc_palier":          # v40 : écran de palier du POC refonte, valeurs lues par ancres
                            zones = None if palier_confirme(nouvelles, (config.get("poc_refonte") or {}).get("images_min", 2)) \
                                else lire_palier(outils, png, config, texte, st, journal)
                        if type_img == "bot" or (type_img is None and ocr_ecrans.candidat_bot(texte, config)):
                            zb = None
                            if type_img is None or not _bot_texte_complet(texte, config):      # v27 : texte entier insuffisant -> zones
                                zb = lire_zones_bot(outils, png, config)
                            if type_img is None and not ocr_ecrans.zones_bot_valides(zb):
                                zb = None
                            elif type_img is None:
                                type_img = "bot"
                            if type_img == "bot":
                                zones = {"armes_sjw_vides": zone_armes_bot(png, config), "bot": zb}
                        vus[h] = (texte, zones)
                        _garder(ocr_debug, vid, f"tri{tri}", t, texte or st.pop("rapide_rejete", ""), png, type_img if type_img == "bot" else None)
                    if ocr_ecrans.detecter(texte) in RESULTATS_TYPES:
                        detectes.append(t)
                    if tri == 3 and not jeu_vu and ocr_ecrans.ecran_de_jeu(texte, config):
                        jeu_vu = True
                    if tri == 3 and not ressemble and libelles_inconnus.ressemble_score(texte):
                        ressemble = True                 # v37.1 : écran de score sans libellé reconnu (même test que la collecte, page web exclue)
                    nl = ocr_ecrans.lectures_depuis_texte(texte, meta, config, source, t, zones)
                    _elements_hud(png, config, nl)
                    nouvelles += nl
                    Path(png).unlink(missing_ok=True)
                if tri == 4 and complet and nouvelles:       # v37.1 : le tri 4 a lu un écran : plus d'écran de score « non reconnu »
                    pc["ecran_jeu"] = True
                    pc.pop("ecran_score_non_reconnu", None)
                if tri == 3 and complet:
                    if jeu_vu or nouvelles:
                        pc["ecran_jeu"] = True                       # v37 : un écran de jeu vu : plus jamais « hors sujet probable »
                    elif decision and ressemble:
                        pc["ecran_score_non_reconnu"] = True       # v37.1 : jamais de rejet : la vidéo reste marquée, tri 4 (si ≤ max_minutes), toujours en dernier
                        journal("  écran de score non reconnu au tri 3 : pas de rejet, à vérifier")
                    elif decision:
                        pc["rejet"], pc["tri3"], pc["tri4"], pc["date"] = "actualites", "fait", "inutile", jour
                        journal("  aucun écran de jeu au tri 3 : actualités, vidéo rejetée")
                        return lectures, None, False
                    if longue:                                       # vidéo > max_minutes : tri 3 seul, pas de tri 4
                        pc["tri3"], pc["tri4"], pc["date"] = "fait", "inutile", jour
                        lectures = fusionner_ecrans(lectures, vid, nouvelles, config, duree_s=minutes * 60)
                        return lectures, f"{vid} : durée {meta.get('duration')} hors limite ({cfg['max_minutes']} min), tri 4 non fait", False
                lectures = fusionner_ecrans(lectures, vid, nouvelles, config, duree_s=minutes * 60)
                # v21 : HUD de fin de run (chrono lu ≤ 5 s) -> les 2 images suivantes (1 img/s) : le HUD y a souvent un chrono illisible
                # mais des Points plus récents (SPEC v19 : chrono HUD déduit) ; les tri 3 sautent une image sur deux
                suivis = pc.setdefault("hud_suite", [])
                for h in [x for x in lectures if x["video_id"] == vid and (x.get("detail") or {}).get("ecran") == "combat"
                          and x["detail"]["chrono_hud"] <= config.get("gb", {}).get("hud_chrono_points_s", 5) and x["t"] is not None]:
                    if int(h["t"]) in suivis or horloge() > fin:
                        continue
                    suivis.append(int(h["t"]))
                    suite = []
                    for t_s, png_s in outils.images(chemin, [(int(h["t"]) + 1, 2, 1)], tmp, prefixe=f"h{int(h['t'])}_"):
                        if t_s > minutes * 60:
                            Path(png_s).unlink(missing_ok=True)
                            continue
                        texte_s = _ocr_image(outils, png_s, langs, cfg, st, complet=True)
                        _garder(ocr_debug, vid, "suite_hud", t_s, texte_s, png_s)
                        ls = ocr_ecrans.lectures_depuis_texte(texte_s, meta, config, source, t_s)
                        _elements_hud(png_s, config, ls)
                        suite += [l for l in ls if (l.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")]
                        Path(png_s).unlink(missing_ok=True)
                    st["images"] += 2
                    lectures = fusionner_ecrans(lectures, vid, suite, config, duree_s=minutes * 60)
                # 21/12 : écran RESULT du BOT : images voisines à 1 img/s (règle v27 « même temps sur >= 2 images »), une fois par écran
                suivis_b = pc.setdefault("bot_suite", [])
                if not any(l["video_id"] == vid and l["mode"] == "bot" and l["confidence"] == "sur" for l in lectures):
                    for t_b in sorted({int(l["t"]) for l in nouvelles if l["mode"] == "bot" and l.get("t") is not None and not est_texte(l)}):
                        if any(abs(t_b - x) <= 8 for x in suivis_b) or horloge() > fin:
                            continue
                        suivis_b.append(t_b)
                        suite, n_img = lire_bot_suite(vid, meta, outils, config, chemin, tmp, t_b, minutes * 60, langs, ocr_debug, source)
                        st["images"] += n_img
                        journal(f"  écran BOT à {t_b} s : {n_img} image(s) voisines, {len(suite)} lecture(s)")
                        lectures = fusionner_ecrans(lectures, vid, suite, config, duree_s=minutes * 60)
                # v40 : écran de palier (POC refonte) : images voisines à 1 img/s (vote ≥ 2 images), une fois par écran
                suivis_p = pc.setdefault("palier_suite", [])
                for t_p in sorted({int(l["t"]) for l in nouvelles + [x for x in lectures if x["video_id"] == vid]
                                   if (l.get("detail") or {}).get("v40") and l.get("t") is not None}):
                    if any(abs(t_p - x) <= (config.get("poc_refonte") or {}).get("suite_apres_s", 8) for x in suivis_p) or horloge() > fin:
                        continue
                    suivis_p.append(t_p)
                    suite, n_img = lire_palier_suite(vid, meta, outils, config, chemin, tmp, t_p, minutes * 60, langs, journal, ocr_debug, source,
                                                     deja=[x for x in nouvelles + lectures if (x.get("detail") or {}).get("v40") and x.get("t") is not None
                                                           and abs(x["t"] - t_p) <= 1])
                    st["images"] += n_img
                    journal(f"  écran de palier à {t_p} s : {n_img} image(s) voisines, {len(suite)} lecture(s)")
                    lectures = fusionner_ecrans(lectures, vid, suite, config, duree_s=minutes * 60)
                # 21/12 : BOT sans chrono sûr / POC sans écran de palier après le tri 4 : toute la vidéo balayée, une fois
                if tri == 4 and minutes and "bot" in meta.get("mode_guess", []) and not pc.get("balayage_bot") and horloge() <= fin \
                        and not any(l["video_id"] == vid and l["mode"] == "bot" and l["confidence"] == "sur" for l in lectures):
                    trouvees, n_img, _ = balayer_bot(vid, meta, outils, config, chemin, tmp, minutes * 60, langs, journal, ocr_debug, source,
                                                     deja=suivis_b, fin=fin, horloge=horloge)
                    complet = pc_preuve_fin.balayage_fini(pc, "balayage_bot", horloge() <= fin) and complet
                    st["images"] += n_img
                    lectures = fusionner_ecrans(lectures, vid, trouvees, config, duree_s=minutes * 60)
                    nouvelles += trouvees
                # 27/12 : RESULT qui montre le record et non la run filmée : temps de la run lu sur le HUD de fin, une fois
                if tri == 4 and minutes and "bot" in meta.get("mode_guess", []) and not pc.get("hud_bot") and horloge() <= fin \
                        and any(hud_bot.record_affiche(l) is not None for l in lectures if l["video_id"] == vid):
                    pc["hud_bot"] = True
                    trouvees, n_img = lire_hud_bot(vid, outils, chemin, tmp, lectures, ocr_debug)
                    st["images"] += n_img
                    journal(f"  HUD de fin BOT : {n_img} image(s), run prouvée : {', '.join(str(l['score']) for l in trouvees) or 'aucune'}")
                    lectures = fusionner_ecrans(lectures, vid, trouvees, config, duree_s=minutes * 60)
                    nouvelles += trouvees
                if tri == 4 and minutes and "poc" in meta.get("mode_guess", []) and not pc.get("balayage_poc") and horloge() <= fin \
                        and not any(l["video_id"] == vid and (l.get("detail") or {}).get("v40") for l in lectures):
                    trouvees, n_img, _ = balayer_palier(vid, meta, outils, config, chemin, tmp, minutes * 60, langs, journal, ocr_debug, source,
                                                        fin=fin, horloge=horloge)
                    complet = pc_preuve_fin.balayage_fini(pc, "balayage_poc", horloge() <= fin) and complet
                    st["images"] += n_img
                    lectures = fusionner_ecrans(lectures, vid, trouvees, config, duree_s=minutes * 60)
                    nouvelles += trouvees
                # v12 : écran Results lu jusqu'à la fin de la vidéo ; chrono HUD ≤ 15 s -> on cherche l'écran qui suit
                lus = pc.setdefault("results_lus", [])            # [[début, fin]] déjà lus (aucune relecture au tri 4)
                couvert = lambda t: any(a <= t <= b for a, b in lus + pc.get("results_vides", []))
                res_t = detectes + [l["t"] for l in lectures if l["video_id"] == vid and _est_results_gb(l) and l["t"] is not None]
                departs = [(t, False) for t in sorted(set(detectes))]
                departs += [(h["t"], True) for h in lectures
                            if h["video_id"] == vid and (h.get("detail") or {}).get("ecran") == "combat"
                            and h["detail"]["chrono_hud"] <= seuil_fin and h["t"] is not None
                            and not any(h["t"] <= r <= h["t"] + 90 for r in res_t)]
                departs += departs_guides(lectures, vid, res_t, seuil_fin, config)      # v54 : HUD à chrono > 15 s : Results cherché vers t + chrono
                departs += departs_chapitres(meta, res_t, minutes * 60 if minutes else None, config)      # 06/12 : avant chaque chapitre de la description
                for t_dep, cherche in sorted(departs):
                    if couvert(t_dep):
                        continue
                    if horloge() > fin:
                        complet = False
                        break
                    trouvees, n_img, trouve_t, dernier = lire_results_gb(vid, meta, outils, config, chemin, tmp, t_dep, minutes * 60,
                                                                         langs, journal, ocr_debug, source, cherche)
                    (lus if trouve_t is not None else pc.setdefault("results_vides", [])).append([t_dep, dernier])      # v56 : fenêtre sans Results ≠ « lue »
                    st["images"] += n_img
                    lectures = fusionner_ecrans(lectures, vid, trouvees, config, duree_s=minutes * 60)
                    nouvelles += trouvees
                # v55 : Results visible seulement dans les dernières secondes (pqw3q_sOO9U, JypGHz1DBZg) : passe dense sur la fin de la vidéo
                if "gb" in meta.get("mode_guess", []) and minutes and not pc.get("fin_dense") and horloge() <= fin \
                        and pc_fin.fin_a_lire(lectures, vid, minutes * 60, config):
                    pc["fin_dense"] = True
                    t_f, pas_f = pc_fin.fenetre_fin(minutes * 60, config)
                    trouvees, n_img, _, dernier = lire_results_gb(vid, meta, outils, config, chemin, tmp, t_f, minutes * 60, langs, journal,
                                                                  ocr_debug, source, True, pas=pas_f, zones_max=pc_fin.reglages(config)["fin_zones_max"])
                    st["images"] += n_img
                    journal(f"  fin de vidéo lue de {t_f} s à {dernier} s (pas {pas_f} s) : {n_img} image(s), {len(trouvees)} lecture(s)")
                    lectures = fusionner_ecrans(lectures, vid, trouvees, config, duree_s=minutes * 60)
                    nouvelles += trouvees
                # v56 : aucun écran Results GB trouvé nulle part : balayage de toute la vidéo (une fois), au lieu de se limiter aux fenêtres du HUD
                if "gb" in meta.get("mode_guess", []) and minutes and not pc.get("balayage") and horloge() <= fin \
                        and pc_fin.balayage_requis(lectures + nouvelles, vid, config):
                    pc["balayage"] = True
                    trouvees, n_img, _ = balayer_results(vid, meta, outils, config, chemin, tmp, minutes * 60, langs, journal, ocr_debug, source,
                                                         pas=pc_fin.reglages(config)["balayage_pas_s"])
                    st["images"] += n_img
                    lectures = fusionner_ecrans(lectures, vid, trouvees, config, duree_s=minutes * 60)
                    nouvelles += trouvees
                if pc.get("fenetres") and minutes and horloge() <= fin:      # 24/12 : fenêtres demandées (relectures_manuelles)
                    trouvees, n_img = balayer_fenetres(vid, meta, outils, config, chemin, tmp, pc.pop("fenetres"), minutes * 60, langs, journal,
                                                       ocr_debug, source, pas=pc_fin.reglages(config)["balayage_pas_s"])
                    st["images"] += n_img
                    lectures = fusionner_ecrans(lectures, vid, trouvees, config, duree_s=minutes * 60)
                    nouvelles += trouvees
                # v28 : Results GB non `sûr` sans aucun HUD de fin de run dans les `gb.hud_amont_s` s qui précèdent -> on lit ces images
                # une fois (1 img/s) : un HUD à chrono ≤ 5 s ou à Points récents confirme le Final Score (SPEC v19/v21)
                amont, amont_s = pc.setdefault("hud_amont", []), config.get("gb", {}).get("hud_amont_s", 30)
                for r in [x for x in lectures if x["video_id"] == vid and x["mode"] == "gb" and x.get("score") is not None
                          and x["score_source"] in SOURCES_RESULTATS and x.get("t") is not None
                          and (x.get("confidence") != "sur" or not hud_elements_suffisants(lectures, vid, x["t"], amont_s))]:
                    t_r = int(r["t"])
                    a_hud = hud_elements_suffisants(lectures, vid, t_r, amont_s) and any(h["video_id"] == vid and (h.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")
                                and 0 <= t_r - h["t"] <= amont_s and (h["detail"].get("hud_points") is not None
                                                                      or (h["detail"].get("chrono_hud") or 99) <= 5)
                                for h in lectures if h["t"] is not None)
                    if a_hud or t_r in amont or horloge() > fin:
                        continue
                    amont.append(t_r)
                    debut_a = max(0, t_r - amont_s)
                    suite = []
                    for t_s, png_s in outils.images(chemin, [(debut_a, t_r - debut_a, 1)], tmp, prefixe=f"a{t_r}_"):
                        texte_s = _ocr_image(outils, png_s, langs, cfg, st, complet=True)
                        _garder(ocr_debug, vid, "hud_amont", t_s, texte_s, png_s)
                        ls = ocr_ecrans.lectures_depuis_texte(texte_s, meta, config, source, t_s)
                        _elements_hud(png_s, config, ls)
                        suite += [l for l in ls if (l.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")]
                        Path(png_s).unlink(missing_ok=True)
                    st["images"] += t_r - debut_a
                    journal(f"  HUD de fin cherché de {debut_a} à {t_r} s : {len(suite)} lecture(s)")
                    lectures = fusionner_ecrans(lectures, vid, suite, config, duree_s=minutes * 60)
                # 23/12 (SJGCu1iH6W8 déclarée « sans écran Results » alors qu'il existait) : vidéo toujours sans lecture sûre après le tri 4 ->
                # planche des 40 dernières secondes publiée (docs/essais/ocr/fin), pour vérifier à l'œil avant toute conclusion
                if tri == 4 and minutes and not any(l["video_id"] == vid and l.get("confidence") == "sur" for l in lectures):
                    pc_preuve_fin.planche_fin(outils, chemin, minutes * 60, vid, journal=journal)
                    if "gb" in meta.get("mode_guess", []) and not any(l["video_id"] == vid and l.get("score") is not None
                                                                     and l.get("score_source") in SOURCES_RESULTATS for l in lectures):
                        pc_preuve_fin.planche_entiere(outils, chemin, minutes * 60, vid, journal=journal)   # aucun Results lu : où est-il ?
                n_ecrans = len(nouvelles)
                journal(f"  tri {tri} : {st['images']} image(s), {st['candidates']} lue(s) à l'OCR complet, "
                        f"{n_ecrans} écran(s) lu(s), {st['lentes']} trop lente(s), {st['doublons']} doublon(s), "
                        f"{int(horloge() - t0)} s" + ("" if complet else " — BUDGET DÉPASSÉ"))
                if not complet:
                    pc["date"] = jour
                    pc["essais"] = pc.get("essais", 0) + 1
                    if pc["essais"] < cfg.get("essais_max", 2):
                        pc[f"tri{tri}"] = "partiel"
                        return lectures, f"{vid} : images tri {tri} partielles (budget {cfg.get('budget_video_min', 15)} min), reprises au prochain passage", False
                    pc[f"tri{tri}"] = "fait"
                    return lectures, f"{vid} : images tri {tri} abandonnées après {pc['essais']} essais (budget dépassé)", False
                pc[f"tri{tri}"], pc["date"] = "fait", jour
                if tri == 3 and suffisant(lectures, vid, set(meta.get("mode_guess", []))):
                    pc["tri4"] = "inutile"
                    break
            if apres is not None:
                apres(chemin, tmp)
        except OutilAbsent:
            raise
        except pc_reseau.YoutubeOccupe as e:          # 05/12 : jeton YouTube pris par un autre PC ou anti-bot signalé : reportée, sans anti-bot
            return lectures, f"{vid} : {e} ; reportée au prochain passage", "occupe"
        except Exception as e:
            if est_429(e):
                return lectures, (f"{vid} : 429 / anti-bot YouTube (téléchargement : {nature_blocage(e)}), reportée au prochain passage"
                                  f" ; {message_erreur(str(e), 160)}"), True
            return lectures, f"{vid} : images : {e}", False
    # v15 : GB sans aucun écran reconnu après le tri 4 : libellés de la langue inconnus, la vidéo reste `en_cours`
    if "gb" in meta.get("mode_guess", []) and pc.get("tri4") in ("fait", "inutile") and not any(
            l["video_id"] == vid and l["mode"] == "gb" and (l.get("score") is not None or (l.get("detail") or {}).get("ecran") == "combat")
            and not est_texte(l) for l in lectures):
        langue = langue_video(meta) or meta.get("lang") or "?"
        pc.pop("libelles_inconnus_t", None)
        pc["libelles_inconnus"] = langue
        geree = langue.split("-")[0] in {l for l in ((config.get("gb") or {}).get("libelles") or {}) if not l.startswith("_")}
        # 06/12 : langue sans libellés GB = « non supportée » (à ajouter à config.gb.libelles), plutôt qu'un silence
        cause = (f"libellés {langue} inconnus ou écran Results absent (langue {langue} gérée)" if geree
                 else f"langue {langue} non supportée : libellés {langue} inconnus")
        if pc.get("ocr_absentes"):
            cause += f" ; OCR {'+'.join(pc['ocr_absentes'])} absent de ce PC : lancer outils-pc\\0_demarrer.bat"
        return lectures, f"{vid} : {cause} (aucun écran GB reconnu)", False
    pc.pop("libelles_inconnus", None)
    pc.pop("libelles_inconnus_t", None)
    return lectures, None, False


def instants_inconnus(pc):
    """Instants (s) des écrans à libellés inconnus déjà gardés pour la vidéo. 06/12 (G800ZYLetno, dBlrS78-zmA) : la même clé
    `libelles_inconnus` servait aussi de marque de langue (« es », « ru ») posée en fin de tri 4 ; à la relecture, la chaîne était
    parcourue comme une liste d'instants (`t - "r"` : « unsupported operand type(s) for -: 'int' and 'str' »). Les instants ont
    désormais leur propre clé ; une ancienne liste est reprise, une marque de langue est laissée en place."""
    ancienne = pc.get("libelles_inconnus")
    if isinstance(ancienne, list):
        pc.pop("libelles_inconnus")
        pc.setdefault("libelles_inconnus_t", []).extend(ancienne)
    return pc.setdefault("libelles_inconnus_t", [])


def traiter_miniature(vid, meta, outils, config, lectures, pc, journal=lambda m: None, telecharger=None):
    """v34, tri 2 : texte OCR de la miniature (`miniature.py`) lu avec les règles du tri 1 -> lecture provisoire (`score_source: miniature`,
    `exact: false`, `a_verifier`) ; une miniature qui ressemble à un écran RESULT est en plus lue comme un écran. Une fois par vidéo
    (`pc.tri2` = `fait` | `absent` ; une erreur de l'OCR ne marque rien). Retourne les lectures."""
    cfg = miniature.reglages(config)
    if pc.get("tri2") in ("fait", "absent") or not cfg["actif"]:
        return lectures
    with tempfile.TemporaryDirectory() as tmp:
        try:
            nouvelles, plein, etat = miniature.lire(vid, meta, outils, config, tmp, langues_ocr(meta, config["pc"]["images"]), telecharger, journal)
        except OutilAbsent:
            raise
    if etat == "erreur":
        return lectures
    pc["tri2"] = etat
    ecrans = ocr_ecrans.lectures_depuis_texte(plein, meta, config, "miniature") if plein and ocr_ecrans.detecter(plein) in RESULTATS_TYPES else []
    lectures = [l for l in lectures if not (l["video_id"] == vid and (l.get("detail") or {}).get("texte_miniature"))]
    avec_ecran = {l["mode"] for l in lectures if l["video_id"] == vid and _est_ecran(l) and l.get("score") is not None}
    avec_texte = {l["mode"] for l in lectures if l["video_id"] == vid and l.get("score") is not None and est_texte(l)}
    gardees = []
    for n in nouvelles:
        seule = n["mode"] not in avec_texte       # la miniature est la seule source de score : accord plus strict (`accord_seul`, 3)
        if n["mode"] not in avec_ecran and (not seule or n["detail"].get("votes_miniature", 0) >= cfg["accord_seul"]):
            lectures.append(n)
            gardees.append(n)
    if any(e.get("score") is not None for e in ecrans):
        lectures = fusionner_ecrans(lectures, vid, [e for e in ecrans if e.get("score") is not None], config)
    if gardees:
        journal("  miniature : " + ", ".join(f"{n['mode']} {n['score']}" for n in gardees))
    return lectures


def passage_rotation(vid, week, outils, chemin, tmp, meta, d, journal):
    """Relevé de la rotation d'une vidéo déjà téléchargée (SPEC_ROTATION) ; ne lève jamais : `erreur` + trace dans le journal."""
    try:
        cfg = rotation.charger_config()
        ctx = rotation.contexte(week, vid, RACINE, cfg)
        if ctx is None:
            return "absent"
        db = builds_db()
        cartes = None
        try:
            import portraits
            cartes = portraits.charger_cartes(RACINE / "data" / "icons") or None
        except Exception:
            cartes = None
        etat = rotation.passage_video(outils, chemin, ctx, cfg, db, tmp, journal, ocr=rotation.ocr_recharge(outils, tmp), ocr_t=rotation.ocr_chrono(outils, tmp), cartes=cartes, racine=RACINE,
                                      duree_s=duree_minutes(meta.get("duration")) and duree_minutes(meta.get("duration")) * 60)
        journal(f"  rotation {vid} : {etat}")
        return etat
    except OutilAbsent:
        raise
    except Exception as e:
        journal(f"  rotation {vid} : erreur {e}")
        return "erreur"


def builds_db():
    import builds as B
    return B.charger_db(RACINE)


# --- état du passage, relance anti-bot (discussion 1, critère de gel n° 3) ---------------------------------------------

def passage_builds(semaine, outils, git=None, journal=None, force=False, pptx=True, reseau=None, limite_s=None):
    """Étape 2 sur le PC : images de composition des vidéos du top 10 (`composition.fournisseur_pc`), calcul des builds,
    PowerPoint, puis commit/push de `data/builds`. Retourne la liste des builds. 06/12 : `reseau` -> yt-dlp sous le jeton YouTube."""
    journal = journal or (lambda m: None)
    if reseau is not None and hasattr(reseau, "jeton_youtube") and getattr(outils, "jeton", "absent") is None:
        outils.jeton = reseau.jeton_youtube
        outils.journal = journal
    if git:
        git.tirer()
    # 06/12 : builds automatiques en fin de daily : les modules de l'étape 2 ont pu être chargés AVANT le pull (rotation importe builds) ;
    # on les recharge depuis le disque pour calculer avec le code tout juste récupéré (sinon : anciennes zones, « composition GB non décrite »).
    import importlib
    for nom in ("icones", "portraits", "sjw_glyphes", "ecrans_hors_compo", "builds", "composition", "export_pptx"):
        if git and nom in sys.modules:
            try:
                importlib.reload(sys.modules[nom])
            except Exception as e:
                journal(f"  rechargement de {nom} impossible : {e}")
    import builds as B
    import composition
    cfg2 = B.charger_config()
    fournisseur = composition.fournisseur_pc(outils, cfg2, journal)
    journal(f"Builds — semaine {semaine}")
    liste = B.calculer(semaine, RACINE, cfg2, fournisseur=fournisseur, force=force, limite_s=limite_s)
    if pptx:
        try:
            import export_pptx
            fichiers = export_pptx.exporter(semaine, RACINE)
            journal(f"{len(fichiers)} fichier(s) PowerPoint")
        except SystemExit as e:          # python-pptx absent
            journal(f"PowerPoint ignoré : {e}")
    if git:
        git.pousser(f"données: builds {semaine}")
    return liste


def builds_automatiques(reseau, config, semaine, instant=None, passage=None, pause=None):
    """06/12 : fin de passage daily -> builds de la semaine sur le seul PC désigné (etape2.json > auto_pc, défaut pc-boulot), au plus une
    fois toutes les `intervalle_h` h, hors pause anti-bot. Jamais d'échec du passage daily : toute erreur est écrite et ignorée."""
    instant = instant or maintenant()
    ok, raison = pc_builds_auto.a_faire(reseau.nom, instant)
    if not ok:
        if pc_builds_auto.est_designe(reseau.nom):
            print(f"Builds automatiques : {raison}.", flush=True)
        return None
    pause = pause if pause is not None else pc_pause.jusqu_a(instant)
    if pause:
        print(f"Builds automatiques : pause anti-bot jusqu'au {pc_pause.texte(pause)}, reportés.", flush=True)
        return None
    minutes = pc_builds_auto.config().get("max_min")
    try:
        liste = (passage or functools.partial(passage_builds, limite_s=minutes * 60 if minutes else None))(semaine, Outils(config["pc"]), Git(), journal=lambda m: print(m, flush=True), reseau=reseau)
        from collections import Counter
        resume = dict(Counter(b["status"] for b in liste))
        pc_builds_auto.noter(instant, {"semaine": semaine, **resume})
        print(f"Builds automatiques {semaine} : {len(liste)} build(s) — {resume}", flush=True)
        return liste
    except Exception as e:          # git, YouTube, OCR : les builds attendront le passage suivant
        print(f"Builds automatiques : échec ({type(e).__name__} : {str(e)[:200]}), nouvel essai au prochain passage.", file=sys.stderr, flush=True)
        return None


def lancement_du_passage(relance, planifie, seulement=None):
    """v42 : « relance » (tâche ponctuelle `daily relance`) | « planificateur » (`lancer_pc.bat`, option `--planifie`) | « manuel » (.bat d'Alexis,
    `--video`, ligne de commande)."""
    if relance:
        return "relance"
    return "planificateur" if planifie and not seulement else "manuel"


def semaine_vide(d, week):
    """v42 : la semaine ne contient aucune vidéo non rejetée (début de semaine) : « Top 10 couvert » n'a alors pas de sens."""
    return not any(p.get("week") == week and p.get("status") != "rejete" for p in d.processed().values())


def a_traiter_par_le_pc(d):
    """Nombre de vidéos `en_cours` que le PC doit encore traiter (`pc_needed`, tri 4 pas fait), toutes semaines non gelées confondues."""
    return sum(1 for p in d.processed().values() if p.get("status") == "en_cours" and p.get("pc_needed")
               and (p.get("pc") or {}).get("tri4") not in ("fait", "inutile"))


def passage_reporte(d, week, passage, instant, jour, meta, lancement, git, planifier, fichier_report):
    """v42 (discussion 7) : un passage PC daily planifié ou de relance vérifie que le passage GitHub du jour est fait (`_meta.json`,
    `passages.daily` = date du jour). Sinon : bloc « Passage reporté », aucun traitement, relance 30 min plus tard (2 fois au plus)."""
    relance = programmer_report(instant, jour, planifier, fichier_report)
    lignes = [f"- Lancement : {lancement}", "- **Passage reporté : passage GitHub du jour absent**",
              f"- Dernier passage GitHub daily : {meta.get('passages', {}).get('daily') or 'aucun'} (attendu : {jour})",
              "- Aucune vidéo traitée", f"- Relance automatique : {relance}"]
    rapport_pc.ecrire_bloc(d, week, f"pc-{passage}", instant, lignes)
    if git:
        git.pousser(f"données: passage PC {passage} {jour} reporté (GitHub absent)")
    return {"week": week, "traitees": 0, "alertes": ["passage reporté : passage GitHub du jour absent"], "reporte": True,
            "complet": False, "restantes": 0, "a_traiter": 0, "bloquantes": []}


def rattrapage_rotation(d, outils, journal, horloge=time.monotonic, fin=None, cfg=None):
    """v49 : relevé de rotation des vidéos listées dans `rotation.json` > `refaire` (semaines déjà gelées, hors sélection normale), une fois par
    version de `mesure_animation` (rotation.animations_a_jour). Retourne (nombre relevé, reporte : 429 / anti-bot)."""
    cfg = cfg or rotation.charger_config()
    faits = 0
    for x in (cfg.get("refaire") or {}).get("videos", []):
        sem, mode, vid = x["semaine"], x.get("mode", "bot"), x["video_id"]
        if rotation.animations_a_jour(sem, mode, vid, cfg, RACINE):
            continue
        if fin is not None and horloge() > fin:
            journal("  rattrapage rotation : budget de temps atteint, suite au prochain passage")
            break
        journal(f"Rattrapage rotation {vid} ({sem}, {mode}) : relevé + animations")
        meta = (d.videos(sem) or {}).get(vid) or {}
        with tempfile.TemporaryDirectory() as tmp:
            try:
                chemin = outils.telecharger(vid, tmp)
            except OutilAbsent:
                raise
            except pc_reseau.YoutubeOccupe as e:
                journal(f"  {vid} : {e} ; rattrapage reporté")
                return faits, False
            except Exception as e:
                if est_429(e):
                    journal(f"  {vid} : 429 / anti-bot YouTube ({nature_blocage(e)}), rattrapage reporté")
                    return faits, True
                journal(f"  {vid} : téléchargement impossible ({e})")
                continue
            etat = passage_rotation(vid, sem, outils, chemin, tmp, meta, d, journal)
        if etat == "fait":
            faits += 1
    return faits, False


def sonder_youtube(d, week, outils, cfg_pc, journal=lambda m: None):
    """v50 : une seule requête `yt-dlp -F` (aucun téléchargement) sur une vidéo de la semaine. True = formats vidéo listés,
    False = refusée (429, anti-bot, erreur), None = aucune vidéo à sonder. Ne lève jamais."""
    vids = [v for v, p in d.processed().items() if p.get("week") == week] or list(d.videos(week))
    if not vids:
        return None
    try:
        sortie = outils._lancer([cfg_pc["yt_dlp"], *cfg_pc.get("yt_dlp_options", []), "-F", f"https://www.youtube.com/watch?v={vids[-1]}"], 120)
    except Exception as e:
        journal(f"Sonde anti-bot refusée : {str(e)[:150]}")
        return False
    ok = a_format_video(sortie or "")
    journal("Sonde anti-bot : " + ("réussie" if ok else "aucun format vidéo listé"))
    return ok


def miniatures_seules(d, w, outils, config, seulement=None, jour=None, journal=lambda m: None):
    """v50, mode dégradé : tri 2 (miniature, i.ytimg.com) des vidéos `en_cours` de la semaine qui ne l'ont pas eu. Retourne le nombre lu."""
    processed, videos, lectures = d.processed(), d.videos(w), d.lectures(w)
    n = 0
    for vid, p in processed.items():
        if (p.get("week") != w or p.get("status") != "en_cours" or vid not in videos or (seulement and vid not in seulement)
                or (p.get("pc") or {}).get("tri2") in ("fait", "absent")):
            continue
        etat = dict(p.get("pc") or {})
        try:
            lectures = traiter_miniature(vid, videos[vid], outils, config, lectures, etat, journal)
        except OutilAbsent:
            raise
        except Exception as e:
            journal(f"  miniature {vid} : {e}")
            continue
        if etat.get("tri2") in ("fait", "absent"):
            n += 1
            p["pc"] = etat
            p["updated_at"] = jour or p.get("updated_at")
            d.ecrire(f"runs/{w}/_lectures.json", lectures)
            d.ecrire("processed.json", processed)
    return n


def attendre_weekly_github(d, instant, jour, git, dormir, journal, essais=12, pas_s=300):
    """05/12 (choix d'Alexis : weekly PC jeudi 01:00, même heure que le weekly GitHub, qui part souvent 10 à 45 min en retard) : le weekly
    planifié du PC attend que le passage GitHub hebdomadaire soit fait (`passages.weekly` = jour, semaine écoulée), en refaisant un pull toutes
    les 5 min, 60 min au plus ; sinon il continue et le signale. Sans cela, il gèlerait la semaine avant la dernière recherche YouTube."""
    week = semaine_precedente(id_semaine(instant))
    if ((d.meta(week) or {}).get("passages") or {}).get("weekly") != jour and hasattr(git, "pousser"):
        # 31/12 : le cron GitHub de 01h part 3 h trop tard (24/12 et 31/12) et la semaine était gelée sans sa dernière recherche : le PC DEMANDE le
        # passage (le push de ce fichier déclenche `weekly.yml`), sans dépendre du cron.
        try:
            d.ecrire("demandes/weekly.json", {"jour": jour, "demande_a": iso_utc(instant)})
            git.pousser(f"demande: passage hebdomadaire {jour}")
        except (GitErreur, OSError) as e:
            journal(f"demande du passage hebdomadaire impossible : {e}")
    for n in range(essais + 1):
        if ((d.meta(week) or {}).get("passages") or {}).get("weekly") == jour:
            return [f"passage GitHub hebdomadaire attendu {n * pas_s // 60} min"] if n else []
        if n == essais:
            break
        journal(f"Passage GitHub hebdomadaire pas encore fait : nouvel essai dans {pas_s // 60} min ({n + 1}/{essais})")
        dormir(pas_s)
        try:
            git.tirer()
        except GitErreur as e:
            journal(f"pull impossible pendant l'attente : {e}")
    return [f"passage GitHub hebdomadaire absent après {essais * pas_s // 60} min d'attente : semaine traitée sans sa dernière recherche"]


def lancer(passage, instant, d=None, config=None, outils=None, git=None, whisper=False, maximum=None, images=None,
           journal=None, dormir=None, horloge=time.monotonic, ocr_debug=None, seulement=None, refaire=False,
           relance=False, planifier=None, fichier_relance=None, planifie=False, fichier_report=None, ignorer_pause=False, fichier_pause=None,
           reseau=None):
    """`journal(ligne)` : progression (print en production) ; `dormir(s)` : pause entre vidéos (time.sleep en
    production). Les deux sont inertes par défaut (tests). `_lectures.json` et `processed.json` sont écrits après
    chaque vidéo : un arrêt (PC éteint, Ctrl+C) ne perd que la vidéo en cours."""
    t_debut_passage = horloge()
    d, config = d or Donnees(), config or charger_config()
    outils = outils or Outils(config["pc"])
    if reseau is not None and hasattr(reseau, "jeton_youtube") and getattr(outils, "jeton", "absent") is None:
        outils.jeton = reseau.jeton_youtube          # 05/12 : un seul PC du réseau appelle yt-dlp à la fois (même compte YouTube)
        outils.journal = journal or (lambda m: None)
    journal, dormir = journal or (lambda m: None), dormir or (lambda s: None)
    alertes, jour = [], instant.astimezone(PARIS).date().isoformat()
    if passage in ("daily", "weekly", "builds") and getattr(outils, "executer", None) is subprocess.run:
        alertes += pc_disque.controler(RACINE, (config or {}).get("pc"),      # 21/12 : espace libre + purge AVANT d'écrire (OSError 28 du 20/12)
                                        renfort=bool(reseau and reseau.role == "renfort"))
        images_cfg = ((config or {}).get("pc") or {}).get("images") or {}
        exe = trouver_outil(images_cfg.get("tesseract") or "tesseract")      # hors PATH sous Windows
        alertes += pc_langues.assurer(images_cfg, exe[0] if exe else None)      # 24/12 : `rus` jamais installé sur le lycée
    if git:
        git.tirer()
    if passage == "weekly" and planifie and git:
        alertes += attendre_weekly_github(d, instant, jour, git, dormir or (lambda s: None), journal or (lambda m: None))
    renfort = bool(reseau and reseau.role == "renfort")      # PC de renfort : ne lit que des vidéos (verrou par vidéo) ; classement, gel, relectures : le principal
    if reseau:
        reseau.battement()
        if reseau.lire():
            journal(reseau.resume())
            try:
                reseau.nettoyer()
            except Exception:
                pass
        else:
            alertes.append("réseau de PC : GitHub injoignable, aucune vidéo ne sera prise (prudence : éviter deux lectures de la même vidéo)")
    courante = id_semaine(instant)
    week = courante if passage == "daily" else semaine_precedente(courante)
    meta = ouvrir_semaine(d, week)
    if passage == "weekly":
        ouvrir_semaine(d, courante)
    lancement = lancement_du_passage(relance, planifie, seulement)
    if git is not None:      # 05/12 : réparation du code faite avant ce passage (lancer_pc.bat ou crash d'import) -> ligne en tête du rapport
        pc_rapport.REPARATION = pc_reparer.lire_note(RACINE)
    if relance and passage == "daily":       # relance manquée de plus de 2 h (PC éteint, relance de nuit) : annulée, rien n'est traité
        manquee = relance_manquee(instant, (fichier_relance or FICHIER_RELANCE, fichier_report or FICHIER_REPORT))
        if manquee:
            rapport_pc.ecrire_bloc(d, week, f"pc-{passage}", instant, [f"- Lancement : {lancement}", f"- **Relance annulée : heure manquée** ({manquee})",
                                                                      "- Aucune vidéo traitée"])
            if git:
                git.pousser(f"données: relance PC {passage} {jour} annulée (heure manquée)")
            return {"week": week, "traitees": 0, "alertes": ["relance annulée : heure manquée"], "reporte": True,
                    "complet": False, "restantes": 0, "a_traiter": 0, "bloquantes": []}
    # v48 (pause anti-bot) : YouTube limite l'adresse du PC, chaque tentative prolonge la limite -> aucun contact pendant la pause (pc_pause.py)
    pause_fin = pc_pause.jusqu_a(instant, fichier_pause) if (passage in ("daily", "weekly") and not ignorer_pause) else None
    alertes_sonde = []
    if pause_fin and passage == "daily":
        # v50 (03/12) : plus de passage vide pendant la pause. Une seule requête légère (`yt-dlp -F`) sonde l'adresse : si elle passe,
        # la pause est levée et le passage est normal ; sinon mode dégradé (miniatures i.ytimg.com, titres, classement), sans yt-dlp.
        sonde = sonder_youtube(d, week, outils, config["pc"], journal)
        if sonde:
            pc_pause.lever(fichier_pause)
            alertes_sonde.append("sonde anti-bot réussie (1 requête yt-dlp -F) : pause levée, passage normal")
            pause_fin = None
        else:
            alertes_sonde.append(f"sonde anti-bot : {'refusée' if sonde is False else 'aucune vidéo à sonder'} ; mode dégradé "
                                 f"(miniatures, titres, classement, sans yt-dlp) jusqu'au {pc_pause.texte(pause_fin)}")
    # v42.1 : la répétition de 01:15 (après minuit) n'attend pas de passage GitHub « du jour » : celui de la veille au soir est déjà fait.
    # 28/11 : idem avant 18:00 (le passage GitHub du jour n'a lieu qu'à partir de 18:00 : une relance de jour, ex. 12:46, ne l'attend pas).
    # 28/11 (Tâche planifiée) : le garde-fou « GitHub d'abord » ne bloque que s'il n'y a aucune vidéo `en_cours` à traiter par le PC : sinon le passage traite l'existant.
    if (passage == "daily" and lancement != "manuel" and instant.astimezone(PARIS).hour >= 18
            and meta.get("passages", {}).get("daily") != jour and not a_traiter_par_le_pc(d) and not renfort):
        return passage_reporte(d, week, passage, instant, jour, meta, lancement, git, planifier, fichier_report)      # v42 : le passage GitHub du jour n'est pas fait
    pc_cfg = config["pc"]
    debut_passage = horloge()
    fin_passage = debut_passage + pc_cfg.get("budget_minutes", 180) * 60
    outils.horloge, outils.date_limite = horloge, fin_passage
    pause = pc_cfg.get("pause_s", 5)
    journal(f"Passage PC {passage} — semaine {week}")

    antibot, bloquantes = False, []
    suivi_file = {"file": 0, "verrouillees": 0, "laissees": 0, "autre_pc": 0, "anti_bot": 0}     # 05/12 : pourquoi un passage lit 0 vidéo (note du PC)
    alertes_sans_mode = []                  # v53 : vidéos rejetées par le filtre avant téléchargement
    alertes += alertes_sonde
    st_429 = img_429 = bool(pause_fin)      # v48 : weekly pendant la pause anti-bot = hors ligne (classement, gel, nouvelle semaine), aucun téléchargement
    if pause_fin:
        alertes.append(f"pause anti-bot jusqu'au {pc_pause.texte(pause_fin)} : passage hors ligne, aucun téléchargement")
    # 27/11 : sous-titres refusés (429) n'arrêtent plus les images (autre point d'accès, formats souvent OK)
    cfg_img = pc_cfg["images"]
    # v39 §1 : un passage daily traite aussi la semaine écoulée non gelée (au plus une) : candidates top 10 de la semaine écoulée, candidates de la
    # semaine en cours, puis les autres (semaine écoulée d'abord) ; budget et limites partagés. Une semaine N-2 non gelée n'est plus traitée.
    ecoulee = None
    if passage == "daily" and not seulement:
        ecoulee, alerte_n2 = semaine_ecoulee_ouverte(d, courante, config)
        if alerte_n2:
            alertes.append(alerte_n2)
    elif passage == "daily" and (config.get("pc") or {}).get("semaine_ecoulee"):
        # 24/12 : une vidéo prioritaire de la semaine écoulée non gelée doit rester lisible après le reset
        prec = semaine_precedente(courante)
        m_prec, processed_prec = d.meta(prec), d.processed()
        if m_prec and not m_prec.get("frozen") and any(processed_prec.get(v, {}).get("week") == prec for v in seulement):
            ecoulee = prec
    semaines = ([ecoulee] if ecoulee else []) + [week]
    metas = {week: meta}
    for w in semaines:
        metas.setdefault(w, ouvrir_semaine(d, w))
    cpt = {w: {"st": 0, "img": 0} for w in semaines}             # sous-titres et images traités, par semaine
    regles_st, posees = {w: None for w in semaines}, {w: [] for w in semaines}
    a_remplacer = {w: [] for w in semaines}      # 23/12 : lectures d'écran à relire, gardées sur disque tant que rien ne les remplace
    ctx = {"st": maximum or pc_cfg["max_videos"],
           "img": min(maximum, cfg_img["max_videos"]) if maximum else cfg_img["max_videos"], "budget": False, "arret": False}
    ouvertes = [w for w in semaines if not metas[w].get("frozen")]
    for w in semaines:
        if metas[w].get("frozen"):
            alertes.append(f"semaine {w} déjà gelée : rien à traiter")
    for w in ouvertes:
        processed, videos, lectures = d.processed(), d.videos(w), d.lectures(w)
        if not seulement:           # v34 : relecture automatique du top 10 provisoire (règles plus anciennes, aucun Results lu) : principal seulement ; 06/12 : relectures manuelles posées aussi par un renfort (le principal perso pouvait rester muet des heures et les vidéos restaient hors file)
            posees[w] = ([] if renfort else relectures.poser(d, w, config, processed, jour)) + relectures.poser_manuelles(d, w, config, processed, jour)       # v34 + v39 §4 / v40 §8
            if posees[w]:
                journal(f"Relectures posées ({w}) : " + ", ".join(f"{v} ({m})" for v, m in posees[w]))
                if reseau and hasattr(reseau, "liberer_fait"):      # 05/12 : un verrou « fait » de la lecture précédente bloquait la relecture jusqu'à 6 h
                    for v in dict.fromkeys(v for v, _ in posees[w]):
                        try:
                            if reseau.liberer_fait(v):
                                journal(f"  verrou « fait » levé pour la relecture : {v}")
                        except Exception:
                            pass
                d.ecrire("processed.json", processed)
        if refaire:  # diagnostic : la vidéo choisie est retraitée comme si rien n'avait été fait
            for v in (seulement or ()):
                if v in processed and processed[v].get("week", week) == w:      # 24/12 : aussi la semaine écoulée
                    processed[v].pop("pc", None)
                    processed[v].update(status="en_cours", pc_needed=True)
                    a_remplacer[w] += [l for l in lectures if l["video_id"] == v and _est_ecran(l)]
                    lectures = [l for l in lectures if l not in a_remplacer[w]]
        if not renfort:
            lectures, regles_st[w] = regle_sous_titres(d, w, processed, videos, lectures, config, jour, seulement)      # v38 : rejet titre, marquage, sous-titres inutiles
            d.ecrire(f"runs/{w}/_lectures.json", fusion_pc.garder_anciennes(lectures, a_remplacer[w]))
            d.ecrire("processed.json", processed)

    def phase(w, genre):
        """Une semaine, une partie de la file : `genre` None = tout (une seule semaine), "cand" = candidates au top 10, "autres" = le reste."""
        nonlocal antibot, st_429, img_429
        if ctx["arret"] or img_429:
            return
        processed, videos, lectures = d.processed(), d.videos(w), d.lectures(w)
        depart = {fusion_pc.cle_lecture(l) for l in d.lectures(w)}       # 25/12 : repère les lectures arrivées pendant le passage
        base = copy.deepcopy(processed)                                  # 26/12 : repère ce que ce passage a changé lui-même
        lectures = [l for l in lectures if l not in a_remplacer[w]]
        etiquette = f" [{w}]" if len(semaines) > 1 else ""

        def sauver():
            if fusion_pc.reprendre_disque(processed, d.processed(), base):       # 06/12 et 26/12 : ajouts, relectures et lectures des autres PC
                journal("  processed.json : entrées ajoutées ou relues pendant le passage reprises du disque")
            if fusion_pc.reprendre_lectures_disque(lectures, d.lectures(w), videos, depart):       # 21/12 et 25/12 : lectures arrivées pendant le passage
                journal("  _lectures.json : lectures arrivées pendant le passage reprises du disque")
            d.ecrire(f"runs/{w}/_lectures.json", fusion_pc.garder_anciennes(lectures, a_remplacer[w]))
            d.ecrire("processed.json", processed)
            base.clear()
            base.update(copy.deepcopy(processed))

        def titre(vid):
            return (videos.get(vid, {}).get("title") or "")[:50]

        def garde(ordre, cand):
            return [v for v in ordre if genre is None or (v in cand) == (genre == "cand")]

        a_faire = [v for v, p in processed.items() if p.get("week") == w and p["status"] == "en_cours"
                   and (not seulement or v in seulement) and p.get("pc_needed") and (p.get("pc") or {}).get("sous_titres") not in ("fait", "absent", "inutile")]
        ordre, cand = ordre_pc.ordonner(d, w, a_faire, processed, cfg_img["max_minutes"])          # v29 : candidates au top 10 d'abord ; v37 : hors sujet en dernier
        a_faire = garde(ordre, cand)
        limite = ctx["st"]
        if len(a_faire) > limite:
            alertes.append(f"{len(a_faire) - limite} vidéo(s) reportée(s) au prochain passage (limite {maximum or pc_cfg['max_videos']})")
        st_off = not pc_cfg.get("sous_titres_actifs", True)       # v51 : réglage du test anti-bot (pc_local.json)
        lot = [] if (st_429 or st_off or renfort) else a_faire[:max(limite, 0)]
        journal(f"Sous-titres{etiquette} : " + ("désactivés sur ce PC (test anti-bot)" if st_off else "ignorés (429 plus tôt dans ce passage)" if st_429 else f"{len(lot)} vidéo(s)"))
        try:
            for n, vid in enumerate(lot, 1):
                if horloge() > fin_passage:
                    if not ctx["budget"]:
                        alertes.append(f"budget de temps du passage atteint ({pc_cfg.get('budget_minutes', 180)} min) : "
                                       f"{len(lot) - n + 1} vidéo(s) de sous-titres reportée(s)")
                    ctx["budget"] = True
                    break
                ctx["st"] -= 1
                journal(f"[{n}/{len(lot)}] {vid} « {titre(vid)} » : sous-titres…")
                if vid not in videos:
                    alertes.append(f"{vid} : métadonnées absentes de _videos.json")
                    continue
                t0 = horloge()
                lectures, etat, avert = traiter_video(vid, videos[vid], outils, config, lectures, whisper, jour)
                journal(f"  → {etat} ({int(horloge() - t0)} s)")
                if avert:
                    alertes.append(avert)
                    if bloquante(avert):
                        bloquantes.append(avert)
                if etat == "occupe":   # 05/12 : jeton YouTube pris par un autre PC ou anti-bot signalé : on s'arrête, sans pause ni anti-bot
                    st_429 = True
                    break
                if etat == "reporte":  # 429 : on s'arrête, YouTube limite le débit de cette adresse
                    st_429 = True       # v51 : un 429 des sous-titres seuls n'est plus un anti-bot (ni pause ni passage incomplet) quand les images continuent
                    if not (cfg_img["actif"] if images is None else images):
                        antibot = True
                        alertes.append("429 / anti-bot YouTube : sous-titres arrêtés pour ce passage, les vidéos restantes sont reportées (réessayer dans 1 à 2 h)")
                    else:
                        alertes.append("429 YouTube sur les sous-titres : sous-titres arrêtés pour ce passage (les images continuent ; pas de pause)")
                    break
                processed[vid].setdefault("pc", {}).update(sous_titres=etat, date=jour)
                processed[vid]["updated_at"] = jour
                processed[vid]["last_tri"] = max(processed[vid].get("last_tri", 0), 1)
                cpt[w]["st"] += 1
                sauver()
                if n < len(lot):
                    dormir(pause)
        except OutilAbsent as e:
            alertes.append(str(e))
            bloquantes.append(f"outil absent : {e}")
            ctx["arret"] = True
        if img_429 or ctx["arret"] or not (cfg_img["actif"] if images is None else images):
            return
        try:        # v33 : rotations (SPEC_ROTATION) : top 3 du BOT, vidéo déjà téléchargée par les tris 3-4 (ou seulement pour la rotation)
            rotation_cfg = rotation.charger_config()
            ordre_rotation = rotation.a_traiter(w, processed, RACINE, rotation_cfg)      # BOT d'abord, puis POC, GB, HOTM
            a_rotation = set(ordre_rotation)
        except Exception as e:
            ordre_rotation, a_rotation, rotation_cfg = [], set(), {"version": 1}
            alertes.append(f"rotation : sélection impossible ({e})")
        a_images = [v for v, p in processed.items() if p.get("week") == w and v in videos and (not seulement or v in seulement)
                    and ((p["status"] == "en_cours" and p.get("pc_needed") and (p.get("pc") or {}).get("tri4") not in ("fait", "inutile"))
                         or v in a_rotation)]
        tri1.marquer_hors_sujet_semaine(processed, videos, lectures, w, config)       # v37 : les sous-titres peuvent avoir donné un score
        ordre, cand = ordre_pc.ordonner(d, w, a_images, processed, cfg_img["max_minutes"])       # v29 : idem pour les images (anti-bot : on s'arrête quand on peut)
        a_images = garde(ordre, cand)
        if reseau:                  # plusieurs PC : le renfort prend la file par la fin (secours : dans l'ordre si le principal est muet)
            n_file = len(a_images)
            a_images = reseau.ordonner(a_images)
            suivi_file["file"] += len(a_images)
            if len(a_images) < n_file:       # 06/12 : répartition par poids : part d'un PC présent (il la lit à son passage)
                suivi_file["autre_pc"] += n_file - len(a_images)
                alertes.append(f"{n_file - len(a_images)} vidéo(s) laissée(s) à un autre PC (sa part, il passe bientôt)")
            if not reseau.peut_lire():       # pc_lecture = "secours" : un renfort est vivant, il lit ; ce PC garde les tâches légères (classement, git)
                if a_images:
                    suivi_file["laissees"] += len(a_images)
                    alertes.append(f"{len(a_images)} vidéo(s) laissée(s) aux PC de renfort (ce PC ne lit qu'en secours)")
                a_images = []
        places = [i for i, v in enumerate(a_images) if v in a_rotation]      # v36 : entre elles, les vidéos de rotation passent BOT, POC, GB, HOTM
        for i, v in zip(places, sorted((a_images[i] for i in places), key=ordre_rotation.index)):
            a_images[i] = v
        lim_img = ctx["img"]                                                  # --max limite aussi les images
        if reseau and hasattr(reseau, "regime_prudent") and reseau.lire():     # 16/12 : après un anti-bot, quelques vidéos par passage seulement
            prudent = reseau.regime_prudent()
            if prudent and lim_img > prudent["max"]:
                alertes.append(f"régime prudent (anti-bot récent sur le réseau) : {prudent['max']} vidéo(s) par passage, appels YouTube espacés de {prudent['espacement_s']} s")
                lim_img = prudent["max"]
        # 26/12 : plafond de téléchargements par passage et par PC (anti-bot après des rafales de 5-6, surtout sur le lycée)
        plafond = (cfg_img.get("max_par_pc") or {}).get(getattr(reseau, "nom", None))
        if plafond and not maximum and not getattr(reseau, "toute_la_file", False):
            lim_img = min(lim_img, plafond)
        if len(a_images) > lim_img:
            alertes.append(f"{len(a_images) - lim_img} vidéo(s) reportée(s) pour les images (limite {max(lim_img, 0)})")
        lot, restant = a_images, max(lim_img, 0)      # 26/12 : le plafond compte les téléchargements, pas les vidéos sautées
        journal(f"Images (tris 3-4){etiquette} : {min(len(lot), restant)} vidéo(s)")
        echecs = set()

        def clore():
            """Plusieurs PC : la vidéo qui vient d'être lue passe à `fait` (les autres PC la sautent) ; non lue (429, erreur) : verrou levé.
            Les données sont poussées tout de suite : un PC qui s'endort ne perd rien."""
            if not reseau or not reseau.prises:
                return
            faites = 0
            for v in list(reseau.prises):
                if v in echecs:
                    reseau.abandonner(v)
                else:
                    faites += reseau.terminer(v)
            if faites and git:
                try:
                    git.pousser(f"données: {reseau.nom} lecture vidéo {jour}")
                except GitErreur as e:
                    journal(f"  poussée intermédiaire impossible ({e}) : reprise à la fin du passage")
        try:
            for n, vid in enumerate(lot, 1):
                clore()
                if restant <= 0:
                    break
                if horloge() > fin_passage:
                    if not ctx["budget"]:
                        alertes.append(f"budget de temps du passage atteint ({pc_cfg.get('budget_minutes', 180)} min) : "
                                       f"{min(len(lot) - n + 1, restant)} vidéo(s) d'images reportée(s)")
                    ctx["budget"] = True
                    break
                if reseau and not reseau.prendre(vid):       # prise par un autre PC (ou GitHub injoignable) : on passe à la suivante
                    journal(f"[{n}/{len(lot)}] {vid} : verrouillée par un autre PC, ignorée")
                    suivi_file["verrouillees"] += 1
                    continue
                journal(f"[{n}/{len(lot)}] {vid} « {titre(vid)} » : images ({', '.join(videos[vid].get('mode_guess', []))})")
                etat = dict(processed[vid].get("pc") or {})
                t0 = horloge()
                apres = None
                if vid in a_rotation:
                    def apres(chemin, tmp, vid=vid, etat=etat):
                        etat["rotation"] = passage_rotation(vid, w, outils, chemin, tmp, videos[vid], d, journal)
                        etat["rotation_version"] = rotation_cfg.get("version", 1)
                try:
                    lectures = traiter_miniature(vid, videos[vid], outils, config, lectures, etat, journal)       # v34 : tri 2
                except OutilAbsent:
                    raise
                except Exception as e:
                    journal(f"  miniature : {e}")
                if vid not in a_rotation and pc_rejets.sans_mode(vid, videos[vid], {**processed[vid], "pc": etat}, lectures, config):
                    processed[vid]["pc"] = etat           # v53 : filtre avant téléchargement (miniature lue, toujours aucun indice)
                    lectures = pc_rejets.rejeter_sans_mode(d, w, vid, processed, lectures, jour)
                    journal("  → sans mode ni score : non téléchargée (rejet sans_mode)")
                    alertes_sans_mode.append(vid)
                    sauver()
                    continue
                reprises = cache.stats["videos_reprises"] if (cache := getattr(outils, "cache", None)) else 0
                lectures, avert, reporte = traiter_images(vid, videos[vid], outils, config, lectures, etat, jour,
                                                          journal, ocr_debug, horloge, apres)
                if not (cache and cache.stats["videos_reprises"] > reprises):     # vidéo du cache : aucune requête à YouTube
                    restant -= 1
                    ctx["img"] -= 1
                if reporte:
                    echecs.add(vid)
                journal(f"  → {int(horloge() - t0)} s" + (f" — {avert}" if avert else ""))
                if avert:
                    alertes.append(avert)
                    if bloquante(avert):
                        bloquantes.append(avert)
                if not reporte and not (avert and bloquante(avert)):
                    cpt[w]["img"] += 1
                if etat:
                    processed[vid]["pc"] = etat
                    processed[vid]["updated_at"] = jour
                if etat.get("rejet") == "actualites":
                    lectures = rejeter_actualites(d, w, vid, processed, lectures, jour)
                    alertes.append(f"{vid} : actualités : aucun écran de jeu, vidéo rejetée")
                    sauver()
                    if n < len(lot):
                        dormir(pause)
                    continue
                tri1.marquer_hors_sujet(processed[vid], videos[vid], lectures, config)
                if etat.get("tri3") == "fait":
                    processed[vid]["last_tri"] = max(processed[vid].get("last_tri", 0), 3)
                if etat.get("tri4") in ("fait", "inutile"):
                    processed[vid]["last_tri"] = 4 if etat["tri4"] == "fait" else processed[vid]["last_tri"]
                    processed[vid]["pc_needed"] = False
                    if any(l["video_id"] == vid and l.get("score") is not None for l in lectures) and not etat.get("libelles_inconnus"):
                        processed[vid]["status"] = "termine"
                sauver()
                if reporte:
                    suivi_file["anti_bot"] += 1
                if reporte is True:                 # 26/12 (OwTyivjqUZ4, 2 blocages sur la même vidéo) : elle ne passe plus devant les autres
                    etat["refus_youtube"] = etat.get("refus_youtube", 0) + 1
                    processed[vid]["pc"] = etat
                    processed[vid]["relecture_dernier"] = True
                    if etat["refus_youtube"] >= REFUS_MAX:
                        processed[vid]["pc_needed"] = False
                        alertes.append(f"{vid} : refusée {etat['refus_youtube']} fois par YouTube, plus téléchargée")
                    sauver()
                if reporte == "occupe":         # 05/12 : un autre PC télécharge depuis trop longtemps ou anti-bot signalé : on rend la main
                    break
                if reporte:
                    antibot = img_429 = True
                    alertes.append("429 / anti-bot YouTube : images arrêtées pour ce passage, les vidéos restantes sont reportées (réessayer dans 1 à 2 h)")
                    break
                if n < len(lot):
                    dormir(pause)
        except OutilAbsent as e:
            alertes.append(str(e))
            bloquantes.append(f"outil absent : {e}")
            ctx["arret"] = True
            echecs.update(reseau.prises if reseau else ())
        finally:
            sauver()
            clore()
        sauver()

    plan = [(w, None) for w in ouvertes] if len(ouvertes) < 2 else [(ecoulee, "cand"), (week, "cand"), (ecoulee, "autres"), (week, "autres")]
    for w, genre in plan:
        phase(w, genre)
    if getattr(outils, "cache", None):
        outils.cache.fermer()
        journal(outils.cache.resume())
    if renfort:         # PC de renfort : pas de classement, de gel ni de rapport commun (le principal s'en charge) ; une note par PC, sans conflit possible
        note = {"pc": reseau.nom, "role": reseau.role, "passage": iso_utc(instant), "semaine": week, "traitees": sum(c["img"] for c in cpt.values()),
                "ecartees_sans_mode": len(alertes_sans_mode),      # 05/12 : vidéos soldées sans téléchargement (verrou « fait » mais non comptées dans `traitees`)
                "uptime_h": uptime_h(), "fin": iso_utc(maintenant()), "passage_paris": instant.astimezone(PARIS).strftime("%d/%m %H:%M"), "alertes": alertes, "file_vue": suivi_file["file"], "verrouillees": suivi_file["verrouillees"],
                "laissees": suivi_file["laissees"], "raison_zero": raison_zero(suivi_file, sum(c["img"] for c in cpt.values()), len(alertes_sans_mode), antibot, ctx)}
        note["en_attente_disque"], note["head"], incoherent = diag_file(d, week, suivi_file, git)
        if incoherent:
            note["raison_zero"] = incoherent
            note["alertes"] = [*note["alertes"], incoherent]
        d.ecrire(f"pcs/{reseau.nom}.json", note)
        if git:
            git.pousser(f"données: renfort {reseau.nom} {jour}")
        return {"week": week, "traitees": note["traitees"], "alertes": alertes, "complet": not alertes, "restantes": 0, "a_traiter": 0, "bloquantes": []}
    if alertes_sans_mode:
        alertes.append(f"filtre avant téléchargement : {len(alertes_sans_mode)} vidéo(s) sans mode ni score rejetée(s) sans téléchargement ({', '.join(alertes_sans_mode)})")
    if (pause_fin or img_429) and not ctx["arret"] and (cfg_img["actif"] if images is None else images):
        # v50 : mode dégradé. Les miniatures viennent de i.ytimg.com (pas de l'anti-bot de yt-dlp) : le tri 2 continue sur toutes les vidéos.
        for w in ouvertes:
            try:
                n_m = miniatures_seules(d, w, outils, config, seulement, jour, journal)
            except OutilAbsent as e:
                alertes.append(f"mode dégradé : miniatures impossibles ({e})")
                break
            if n_m:
                alertes.append(("" if w == week else f"semaine {w} : ") + f"mode dégradé : {n_m} miniature(s) lue(s) (tri 2, sans yt-dlp)")
    if passage == "daily" and not seulement and Path(d.data).resolve() == (RACINE / "data").resolve() and not antibot and not ctx["arret"] and not img_429 and (cfg_img["actif"] if images is None else images) and (not reseau or reseau.peut_lire()):
        try:        # v49 : rotations à refaire (semaines gelées, ex. mesure des animations demandée par Theorycraft)
            n_r, rep = rattrapage_rotation(d, outils, journal, horloge, fin_passage)
            if n_r:
                alertes.append(f"rattrapage rotation : {n_r} vidéo(s) relevée(s) de nouveau (animations [à vérifier])")
            if rep:
                antibot = True
                alertes.append("429 / anti-bot YouTube pendant le rattrapage des rotations : reporté au prochain passage")
        except OutilAbsent as e:
            alertes.append(str(e))
        except Exception as e:
            alertes.append(f"rattrapage rotation : erreur {e}")
    for w in ouvertes:
        restantes_w = sum(1 for p in d.processed().values() if p.get("week") == w and p["status"] == "en_cours")
        if restantes_w:
            alertes.append(("" if w == week else f"semaine {w} : ") + f"{restantes_w} vidéo(s) restent en_cours (tris 3-4 : OCR sur l'image entière, recadrages [EN ATTENTE])")
    if ouvertes:
        journal(f"Terminé en {int((horloge() - debut_passage) // 60)} min : {sum(c['st'] for c in cpt.values())} vidéo(s) de sous-titres, "
                f"{sum(1 for p in d.processed().values() if p.get('week') in ouvertes and p['status'] == 'en_cours')} en_cours")

    resultats = {w: classement.calculer(w, d, config, instant) for w in semaines}
    res = resultats[week]
    if passage == "weekly" and not meta.get("frozen"):
        lignes, provisoires = sum(res["fichiers"].values()), len(res["a_verifier"]) if not res.get("gelee") else 0
        if not config["pc"].get("geler"):
            alertes.append(f"semaine {week} NON gelée (pc.geler = false : tris 3-4 non gérés)")
        elif lignes and provisoires == lignes:
            alertes.append(f"semaine {week} NON gelée : toutes les lignes sont provisoires (SPEC §6)")
        else:
            n = rejeter_sans_score(d, week, jour)
            annoter_non_verifies(d, week)
            meta["frozen"], meta["frozen_at"] = True, iso_utc(instant)
            d.ecrire(f"runs/{week}/_meta.json", meta)
            alertes.append(f"semaine {week} gelée ({n} vidéo(s) rejetée(s) pas_de_score)")
    texte_relance = None
    if antibot:
        bloquantes.insert(0, "anti-bot YouTube (passage incomplet : anti-bot)")
        fin_pause = pc_pause.declencher(instant, pc_cfg.get("pause_antibot_h"), fichier_pause)      # v48 : 1er échec = relance habituelle ; ensuite pause qui s'allonge
        if fin_pause > instant:
            texte_relance = f"aucune : pause anti-bot jusqu'au {pc_pause.texte(fin_pause)}"
        elif relance:
            texte_relance = "aucune (c'était déjà la relance) : prochain passage normal"
        else:
            texte_relance = programmer_relance(instant, jour, planifier, fichier_relance, fin=instant + timedelta(seconds=max(0.0, horloge() - t_debut_passage)))
        alertes.append(f"passage incomplet : anti-bot ; relance : {texte_relance}")
    etats = {}
    for w in semaines:
        proc = [p for p in d.processed().values() if p.get("week") == w]
        restantes = sum(1 for p in proc if p["status"] == "en_cours")
        a_traiter = sum(1 for p in proc if p["status"] == "en_cours" and p.get("pc_needed") and (p.get("pc") or {}).get("tri4") not in ("fait", "inutile"))
        top10_n = ordre_pc.candidates_restantes(d, w, d.processed())      # v29 : après le classement du passage
        etats[w] = dict(complet=not bloquantes and a_traiter == 0, traitees=cpt[w]["st"] + cpt[w]["img"], restantes=restantes, a_traiter=a_traiter,
                        bloquantes=list(bloquantes), relance=texte_relance, top10_n=top10_n)
    if not antibot and not pause_fin and sum(cpt[w]["st"] + cpt[w]["img"] for w in semaines) > 0 and pc_pause.lever(fichier_pause):
        alertes.append("pause anti-bot levée (des vidéos ont été téléchargées)")
    etat = {k: v for k, v in etats[week].items() if k != "top10_n"}

    def rapport():
        for w in semaines:                    # v39 §1 : un bloc par semaine travaillée ; critère de gel n° 3 compté par semaine
            e = etats[w]
            e["bloquantes"] = list(etat["bloquantes"]) if w == week else e["bloquantes"]
            vide = semaine_vide(d, w)
            gel3 = rapport_pc.critere_gel3(d, w, f"pc-{passage}", instant, e["top10_n"], e["bloquantes"], relance=bool(relance),
                                           planifie=(lancement == "planificateur"), vide=vide)
            lignes = entete_etat(e["complet"] if w != week else etat["complet"], e["traitees"], e["restantes"], e["a_traiter"], e["bloquantes"], texte_relance,
                                 (horloge() - debut_passage) / 60, e["top10_n"], gel3,
                                 [(v, p["pc"]["decision_tri3"]) for v, p in d.processed().items()
                                  if p.get("week") == w and (p.get("pc") or {}).get("decision_tri3") and (p.get("pc") or {}).get("date") == jour],
                                 lancement, vide)
            if w != week:
                lignes.append(f"- Semaine écoulée non gelée (traitée avec la semaine {week} : candidates top 10 d'abord, budget partagé)")
            if regles_st[w]:
                r = regles_st[w]
                lignes.append(f"- Sous-titres en attente : {r['avant']} avant la règle → {r['apres']} après ({r['inutiles']} inutiles : hors sujet ou score déjà lu ; "
                              f"{r['rejets']} rejetée(s) sur le titre)")
            if relance:
                lignes.append("- Type : relance automatique (ne compte pas pour le critère de gel n° 3)")
            if git is not None and getattr(git, "conflit_resolu", False):
                lignes.append("- Conflit git résolu automatiquement")
            lignes += lignes_exports_deplaces(git)
            lignes += relectures.lignes_rapport(posees[w])
            lignes += resume_gb(d, w, jour)
            rapport_pc.ecrire_bloc(d, w, f"pc-{passage}", instant, lignes)      # v26 : bloc daté, jamais effacé, propre au PC
            ecrire_rapport(d, w, f"pc-{passage}", instant, None, resultats[w], alertes, lignes)
    if reseau:          # note de ce PC (page d'état docs/etat_pc.md) : un fichier par PC, jamais de conflit
        d.ecrire(f"pcs/{reseau.nom}.json", {"pc": reseau.nom, "role": reseau.role, "passage": iso_utc(instant), "semaine": week,
                                             "traitees": sum(c["img"] + c["st"] for c in cpt.values()), "alertes": alertes,
                                             "ecartees_sans_mode": len(alertes_sans_mode), "uptime_h": uptime_h(), "fin": iso_utc(maintenant()), "passage_paris": instant.astimezone(PARIS).strftime("%d/%m %H:%M"), "file_vue": suivi_file["file"],
                                             "verrouillees": suivi_file["verrouillees"], "laissees": suivi_file["laissees"],
                                             "raison_zero": raison_zero(suivi_file, sum(c["img"] + c["st"] for c in cpt.values()), len(alertes_sans_mode), antibot, ctx)})
    rapport()
    if git:
        conflit_avant = git.conflit_resolu
        try:
            git.pousser(f"données: passage PC {passage} {jour}")
            if git.conflit_resolu and not conflit_avant:       # conflit résolu au push : noté dans le bloc, poussé à part
                rapport()
                git.pousser(f"données: rapport PC {passage} {jour} (conflit git résolu)")
        except GitErreur as e:
            etat["complet"] = False
            etat["bloquantes"].append(f"git : {e}")
            alertes.append(f"git : {e}")
            rapport()
            raise
    return {"week": week, "traitees": cpt[week]["st"], "alertes": alertes, **etat}


def semaine_ecoulee_ouverte(d, courante, config=None):
    """v39 §1 : (semaine écoulée à traiter | None, alerte | None). La semaine précédente (N-1) est traitée par les passages daily tant qu'elle n'est
    pas gelée et qu'il lui reste des vidéos `en_cours` ; AU PLUS UNE semaine écoulée ouverte : une semaine N-2 non gelée n'est plus traitée
    et reçoit l'alerte « semaine non gelée »."""
    prec = semaine_precedente(courante)
    avant = semaine_precedente(prec)
    alerte = None
    # v41 : `pc.semaine_ecoulee` false (défaut, décision d'Alexis 25/11) = coupure nette au reset : les daily ne traitent plus la semaine passée
    if config is not None and not config.get("pc", {}).get("semaine_ecoulee", True):
        return None, None
    m_avant = d.meta(avant)
    if m_avant and not m_avant.get("frozen"):
        alerte = f"semaine {avant} non gelée : plus traitée (au plus une semaine écoulée ouverte : {prec})"
    m_prec = d.meta(prec)
    if not m_prec or m_prec.get("frozen"):
        return None, alerte
    if not any(p.get("week") == prec and p.get("status") == "en_cours" for p in d.processed().values()):
        return None, alerte
    return prec, alerte


DOSSIER_DIAG = RACINE / "logs" / "ocr_diag"


def diagnostic_auto_ids(config):
    """v54 : `config.pc.diagnostic_auto.videos` : vidéos dont les images et textes OCR sont gardés puis publiés (docs/essais/ocr) par le passage."""
    return set(((config.get("pc") or {}).get("diagnostic_auto") or {}).get("videos") or [])


def hud_elements_suffisants(lectures, vid, t_r, amont_s=30, mini_images=2):
    """10/12 (objectif 100 % sûr) : l'élément d'une run se lit sur >= 2 images de HUD (3 losanges chacune) avant son Results ; une seule
    image (SNG 415fGv9R0uE) ou aucune (Debom jmCWHGC3sPs) laissait « élément non identifié ». Vrai si >= `mini_images` instants de HUD
    avec au moins un losange lu tombent dans les `amont_s` s qui précèdent `t_r`."""
    instants = set()
    for h in lectures:
        d = h.get("detail") or {}
        if h.get("video_id") != vid or d.get("ecran") not in ("combat", "combat_sans_chrono") or h.get("t") is None:
            continue
        for t_i, els in (d.get("elements_hud_par_t") or ({str(h["t"]): d.get("elements_hud")} if d.get("elements_hud") else {})).items():
            if any(els or []) and 0 <= t_r - int(float(t_i)) <= amont_s:
                instants.add(int(float(t_i)))
    return len(instants) >= mini_images


def archive_results_actif(config):
    """10/12 : `pc.archive_results.actif` : les images des écrans Results/record GB lus sont publiées (docs/essais/ocr) pour toute vidéo, afin
    de pouvoir relire les chiffres hors ligne quand l'OCR s'améliore (sans re-télécharger YouTube, donc sans anti-bot)."""
    return bool((((config.get("pc") or {}).get("archive_results")) or {}).get("actif"))


def publier_diagnostic_auto(config, resume_fn, git=None, journal=print):
    """v54 : après un passage, publie (docs/essais/ocr) les pièces des vidéos de `diagnostic_auto` présentes dans logs/ocr_diag, puis vide ce
    dossier (une seule publication par lecture). Ne lève jamais : un échec est journalisé, le passage reste valide."""
    # 24/12 (DgJ9oZz6L_Y : écran Results lu, images jamais publiées) : TOUTES les vidéos présentes dans le dossier, pas seulement celles de
    # ce passage : un passage interrompu y laisse ses images, que la publication suivante effaçait sans les copier
    ids = sorted({m.group(1) for f in DOSSIER_DIAG.glob("*.txt")
                  if (m := re.match(r"(.+?)_(?:tri[34]|recherche|balayage|suite_hud|hud_amont|palier|fin)_", f.name))})
    if not ids:
        return []
    try:
        noms = publier_essai(Outils(config["pc"]), DOSSIER_DIAG, RACINE / "docs" / "essais" / "ocr", git, maximum=12,
                             resume=resume_fn(ids), nom_resume="_resume_diag.json")
        for f in DOSSIER_DIAG.glob("*"):
            f.unlink(missing_ok=True)
        ARCHIVE_RESULTATS.clear()
        journal(f"Diagnostic automatique publié dans docs/essais/ocr : {len(noms)} fichier(s) ({', '.join(ids)}).")
        return noms
    except Exception as e:      # noqa: BLE001
        journal(f"Diagnostic automatique non publié : {e}")
        return []


def publier_essai(outils, source, destination, git=None, maximum=8, resume=None, nom_resume="_resume.json"):
    """Diagnostic : copie dans `destination` (docs/essais/ocr, versionné) les textes OCR de `source` (logs/ocr) et les
    images de `maximum` fichiers PAR VIDÉO, en JPEG réduit ; puis commit + push si `git`. Passent d'abord les images
    de recherche de l'écran Results, puis les écrans reconnus (nom de fichier terminé par le type : `_gb_results`,
    `_gb_combat`…, 2 au plus pour le HUD, 4 pour les autres), puis les textes les plus longs. Retourne les noms écrits."""
    source, destination = Path(source), Path(destination)
    textes = sorted(source.glob("*.txt"), key=lambda f: -f.stat().st_size)
    types = {f: (re.search(r"_(gb_\w+|bot|hotm|poc_palier|poc)$", f.stem) or [None, None])[1] for f in textes}
    par_video = {}
    for f in textes:
        m = re.match(r"(.+?)_(?:tri[34]|recherche|balayage|suite_hud|hud_amont|palier)_", f.stem)
        par_video.setdefault(m.group(1) if m else f.stem, []).append(f)
    destination.mkdir(parents=True, exist_ok=True)
    ecrits = []
    if resume is not None:  # lectures et état des vidéos après le passage (diagnostic)
        (destination / nom_resume).write_text(json.dumps({**resume, "fichiers_logs_ocr": sorted(f.name for f in source.glob("*.txt")),
                                                          "textes_recherche": {f.name: f.read_text(encoding="utf-8", errors="replace")
                                                                               for f in sorted(source.glob("*_recherche_*.txt"))}},
                                                         ensure_ascii=False, indent=1), encoding="utf-8")
        ecrits.append(nom_resume)
    t_de = lambda f: int((re.search(r"_(?:tri[34]|recherche|balayage|suite_hud|hud_amont|palier)_(\d+)", f.stem) or [0, 0])[1])
    for fichiers in par_video.values():
        reconnus = sorted((f for f in fichiers if types[f] in ("gb_results", "gb_results_partiel", "gb_record", "bot", "poc_palier")), key=t_de)
        if len(reconnus) > 6:                                    # écrans Results / record : répartis du début à la fin (6 : 2 runs x 3 images)
            reconnus = [reconnus[round(k * (len(reconnus) - 1) / 5)] for k in range(6)]
        combats = sorted((f for f in fichiers if types[f] == "gb_combat"), key=t_de)
        choisis = list(dict.fromkeys(reconnus + combats[:1] + combats[-1:]))
        if combats:       # images juste après le dernier HUD de la vidéo : l'écran Results, dans une langue peut-être inconnue
            apres = sorted((f for f in fichiers if types[f] is None and t_de(f) > t_de(combats[-1])), key=t_de)
            if apres:
                choisis += list(dict.fromkeys(apres[round(k * (len(apres) - 1) / 3)] for k in range(4)))
        choisis += sorted((f for f in fichiers if "_tri3_" in f.stem and f not in choisis), key=t_de)[-4:]   # fin de vidéo (langue inconnue)
        tri4 = sorted((f for f in fichiers if "_tri4_" in f.stem and f not in choisis), key=t_de)
        if tri4:                                                 # milieu de vidéo (langue inconnue) : 3 images réparties
            choisis += list(dict.fromkeys(tri4[round(k * (len(tri4) - 1) / 2)] for k in range(3)))
        choisis += [f for f in fichiers if "_recherche_" in f.stem and f not in choisis][:2]
        choisis += [f for f in fichiers if f not in choisis]
        for f in choisis[:maximum]:
            png = f.with_suffix(".png")
            if png.exists():
                jpg = destination / (f.stem + ".jpg")
                outils._lancer([outils.cfg["images"]["ffmpeg"], "-nostdin", "-v", "error", "-y", "-i", str(png), "-q:v", "4", str(jpg)], 60)
                ecrits.append(jpg.name)
            shutil.copyfile(f, destination / f.name)
            ecrits.append(f.name)
    if git and ecrits:
        git.pousser_chemin("essai: images et textes OCR du PC", str(destination))
    return ecrits


def bilan_essai(d, week, ids, config):
    """Diagnostic des vidéos de test GB : par vidéo, résolution (formats proposés, image lue), écrans Results lus (RC,
    Final Score, contrôle, notes), HUD de fin de run et écart `Points` HUD / `Final Score` en %, puis les lignes
    `gb.json` des joueurs concernés (somme des runs)."""
    lectures, processed, videos = d.lectures(week), d.processed(), d.videos(week)
    fenetre = (config.get("gb") or {}).get("hud_results_fenetre_s", 60)
    bilan = {}
    for v in sorted(ids):
        huds = [l for l in lectures if l["video_id"] == v and (l.get("detail") or {}).get("ecran") == "combat"]
        pc_ = (processed.get(v) or {}).get("pc") or {}
        resultats = []
        for l in sorted((x for x in lectures if x["video_id"] == v and x["mode"] == "gb" and x.get("score") is not None
                         and x["score_source"] in ("debut-fin", "video-complete")), key=lambda x: x["t"] or 0):
            hud = max((h for h in huds if h["t"] is not None and l["t"] is not None and h.get("damage") is not None
                       and 0 <= l["t"] - h["t"] <= fenetre), key=lambda h: h["t"], default=None)
            d_ = l.get("detail") or {}
            resultats.append({"t": l["t"], "rage_count": l["score"], "final_score": l["damage"], "stage": l["stage"],
                              "confidence": l["confidence"], "hunter_rank_lus": d_.get("hunter_ranks_lus"),
                              "rc_images": d_.get("rc_images"), "final_images": d_.get("final_images"),
                              "hud_points": hud["damage"] if hud else None,
                              "ecart_hud_final_pct": round((l["damage"] - hud["damage"]) / hud["damage"] * 100, 3)
                              if hud and l["damage"] else None, "notes": l["notes"]})
        bilan[v] = {"titre": (videos.get(v) or {}).get("title"), "duree": (videos.get(v) or {}).get("duration"),
                    "formats_disponibles_p": pc_.get("hauteurs"), "image_lue_px": pc_.get("image_taille"),
                    "ecran_results_lu": bool(resultats),
                    "hud": [{"t": h["t"], "chrono": h["detail"]["chrono_hud"], "points": h["detail"].get("hud_points"),
                             "boss_rage_count": h["detail"]["hud_rage_count"]} for h in huds],
                    "resultats": resultats,
                    "lectures_texte": [{"source": l["score_source"], "score": l["score"], "damage": l.get("damage")}
                                       for l in lectures if l["video_id"] == v and l["mode"] == "gb"
                                       and l["score_source"] in ("titre", "description", "sous-titres")]}
    lignes = [{"channel": r["channel"], "video_ids": r["video_ids"], "total": r["score"]["total"], "runs": r["score"]["runs"],
               "rank": r["rank"], "confidence": r["confidence"], "notes": r["notes"],
               "runs_detail": [{k: x.get(k) for k in ("video_id", "t", "team", "damage", "exact", "score_source")} for x in r["runs_detail"]]}
              for r in d.lire(f"runs/{week}/gb.json", []) if set(r["video_ids"]) & set(ids)]
    return {"par_video": bilan, "lignes_gb": lignes}


def normaliser_argv(argv):
    """v26 : la tâche de relance anti-bot lance `lancer_pc.bat daily relance` (mot nu) ; l'option est `--relance`. Le 15/11 à 02:32
    `pc.py: error: unrecognized arguments: relance` : la relance n'a jamais tourné."""
    return ["--relance" if x == "relance" else x for x in argv]


def _echec_bloc(a, cause):
    """v26 : écrit le bloc « Passage complet : non » d'un passage daily/weekly qui échoue (jamais d'exception, jamais de push
    après une erreur git : le prochain passage commite le bloc, `Git.tirer`)."""
    if a.passage not in ("daily", "weekly"):
        return
    try:
        signaler_echec(a.passage, parse_iso(a.maintenant) if a.maintenant else maintenant(), cause,
                       lancement=lancement_du_passage(a.relance, a.planifie, a.video),
                       git=None if (a.no_git or cause.startswith(("git", "fichier"))) else Git())
    except Exception:
        pass


if __name__ == "__main__":
    for flux in (sys.stdout, sys.stderr):  # titres coréens / japonais : la console Windows (cp1252) planterait sinon
        flux.reconfigure(encoding="utf-8", errors="replace")
    if os.name == "nt":                    # 06/12 : la console affichait l'UTF-8 en cp850 (« tÃ©lÃ©chargement ») : page de code UTF-8
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("passage", choices=["daily", "weekly", "builds", "ytdlp-test", "ytdlp-profil", "reseau", "cookies", "identite", "diagnostic-arret"],
                    help="builds : étape 2 (images de composition, builds, PowerPoint) ; ytdlp-test : cherche les réglages yt-dlp qui passent l'anti-bot")
    ap.add_argument("--mode", choices=["poc", "bot", "gb", "hotm"], help="avec builds --video : mode de la vidéo (défaut bot)")
    ap.add_argument("--semaine", help="avec builds : semaine AAAA-MM-JJ (défaut : semaine courante)")
    ap.add_argument("--profil", help="avec ytdlp-profil : dossier du profil Chrome du compte secondaire (ex. \"Profile 1\")")
    ap.add_argument("--toute-la-file", action="store_true", help="lit toute la file, y compris la part des autres PC (verrous par vidéo : pas de doublon ; jeton YouTube et anti-bot inchangés)")
    ap.add_argument("--no-git", action="store_true", help="pas de pull/push (essai local)")
    ap.add_argument("--relance", action="store_true", help="passage de relance (anti-bot) : pas de nouvelle relance programmée")
    ap.add_argument("--ignorer-pause", action="store_true", help="passe outre la pause anti-bot (pc_pause.py) : à n'utiliser que si l'adresse est libre")
    ap.add_argument("--planifie", action="store_true", help="passage lancé par le Planificateur de tâches (lancer_pc.bat l'ajoute) : compte pour le critère de gel n° 3")
    ap.add_argument("--whisper", action="store_true", help="active Whisper (config pc.whisper_cmd requis)")
    ap.add_argument("--max", type=int, help="limite les vidéos traitées, sous-titres ET images")
    ap.add_argument("--video", action="append", help="ne traite que cette vidéo (identifiant YouTube ; répétable)")
    ap.add_argument("--publier-essai", action="store_true",
                    help="comme --garder-ocr, puis copie les meilleures images (JPEG) et textes dans docs/essais/ocr et les pousse")
    ap.add_argument("--images-par-video", type=int, help="avec --publier-essai : nombre d'images publiées par vidéo (défaut 6 à 8)")
    ap.add_argument("--resolution", type=int, help="télécharge les vidéos en hauteur ≤ N pixels (ex. 1080 pour tester les zones en 1080p)")
    ap.add_argument("--refaire", action="store_true", help="avec --video : retraite la vidéo même si elle est déjà faite")
    ap.add_argument("--garder-ocr", action="store_true", help="écrit le texte lu par tesseract et l'image dans logs/ocr/ (diagnostic)")
    ap.add_argument("--maintenant", help="instant simulé ISO 8601 (tests)")
    a = ap.parse_args(normaliser_argv(sys.argv[1:]))
    config = charger_config()
    if a.passage == "cookies":        # diagnostic des cookies YouTube de ce PC (affiché par 0_demarrer.bat)
        import pc_cookies
        lignes, tout_ok = pc_cookies.diagnostic(config["pc"])
        print("\n".join(lignes))
        print("=> YouTube : tout est en place." if tout_ok else "=> YouTube : il manque quelque chose (voir les lignes NON ci-dessus). Sans ça, YouTube bloque (429).")
        sys.exit(0)
    if a.passage == "diagnostic-arret":      # 09/12 : outils-pc\12_diagnostic_arret.bat envoie le diagnostic d'un PC muet au dépôt (aucun copier-coller)
        src = RACINE / "logs" / "diagnostic_arret.txt"
        if not src.exists():
            print("logs\\diagnostic_arret.txt absent : lancer d'abord pipeline\\pc\\diagnostic_arret.ps1", file=sys.stderr)
            sys.exit(1)
        try:
            r = pc_reseau.depuis_config(config["pc"], RACINE)
        except ValueError:
            r = None
        nom = r.nom if r else "pc-inconnu"
        dest = RACINE / "docs" / "essais" / "diagnostic" / f"{nom}-{maintenant().strftime('%Y%m%d-%H%M')}.txt"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        envoye = Git().pousser_chemin(f"diagnostic: arrêt de {nom}", str(dest.relative_to(RACINE)).replace("\\", "/"))
        print("Diagnostic envoyé au dépôt." if envoye else "Rien à envoyer.")
        sys.exit(0)
    if a.passage == "identite":       # identité git de ce PC : la pose si absente (0_demarrer.bat, 8_verifier_taches.bat)
        g = Git()
        posees = g.assurer_identite()
        nom = subprocess.run(["git", "config", "user.name"], cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        mail = subprocess.run(["git", "config", "user.email"], cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        print(f"Identité git : {nom} <{mail}>" + (" (posée à l'instant, locale au dépôt)" if posees else " (déjà définie)"))
        sys.exit(0 if (nom and mail) else 1)
    if a.passage == "reseau":         # test du réseau de PC : battement de cœur + liste des PC vus (outils-pc\11_test_reseau.bat)
        try:
            r = pc_reseau.depuis_config(config["pc"], RACINE)
        except ValueError as e:
            print(f"ERREUR pc_local.json : {e}")
            sys.exit(1)
        if not r:
            print("Ce PC n'a pas de nom : lancer outils-pc\\10_installer_ce_pc.bat d'abord.")
            sys.exit(1)
        ok_b, ok_l = r.battement(), r.lire()
        print(f"Battement envoyé à GitHub : {'OUI' if ok_b else 'NON (identifiants GitHub ? réseau ?)'}")
        print(f"Lecture des autres PC : {'OUI' if ok_l else 'NON'}")
        print(r.resume())
        sys.exit(0 if (ok_b and ok_l) else 1)
    verrou = Verrou(RACINE / "logs" / "pc.lock")
    ok, detenteur = verrou.prendre(a.passage + (f" --video {a.video[0]}" if a.video else ""))
    if not ok:      # un autre passage tourne : on n'ajoute ni yt-dlp ni OCR en parallèle (anti-bot, délais, git). Code 3 = refus, rien n'est perdu.
        print(f"Passage refusé : un autre passage PC tourne déjà ({detenteur}). Relancer quand il est terminé "
              f"(ou supprimer logs\\pc.lock s'il est resté après un arrêt brutal).", file=sys.stderr)
        if a.relance and a.passage == "daily":        # 29/11 : la relance n'est pas perdue, elle est décalée de 30 min
            try:
                print(reporter_relance_verrou(parse_iso(a.maintenant) if a.maintenant else maintenant()), file=sys.stderr)
            except Exception:
                pass
        if a.passage in ("daily", "weekly"):          # v26 : jamais d'échec sans trace
            try:
                signaler_echec(a.passage, parse_iso(a.maintenant) if a.maintenant else maintenant(),
                               f"passage refusé : un autre passage PC tourne déjà ({detenteur})")
            except Exception:
                pass
        sys.exit(3)
    import atexit
    atexit.register(verrou.liberer)
    empecher_veille()
    reseau = None
    try:
        reseau = pc_reseau.depuis_config(config["pc"], RACINE) if not a.no_git else None
    except ValueError as e:
        print(f"ERREUR pc_local.json : {e}", file=sys.stderr)
        sys.exit(1)
    if reseau and a.toute_la_file:
        reseau.toute_la_file = True
    if reseau and reseau.role == "renfort" and a.passage == "weekly":
        print(f"Ce PC est un PC de renfort ({reseau.nom}) : il ne fait que « daily » (lecture des vidéos). « {a.passage} » : PC principal seulement.")
        sys.exit(0)
    if reseau and reseau.role == "renfort" and a.passage == "builds" and not pc_builds_auto.est_designe(reseau.nom):
        # 06/12 : lancé à la main = voulu par Alexis : autorisé sur tout PC (les builds automatiques restent au seul PC de `auto_pc`)
        print(f"Builds lancés à la main sur {reseau.nom} (les builds automatiques sont faits par {pc_builds_auto.config().get('pc')}).", flush=True)
    if verrou.perime and a.passage in ("daily", "weekly") and (verrou.perime.get("passage") or "").split(" ")[0] in ("daily", "weekly"):
        try:      # v26 : le passage précédent est mort sans rien écrire (PC éteint, fenêtre fermée, arrêt brutal) : on le dit
            debut = verrou.perime.get("debut")
            instant_mort = parse_iso(datetime.fromtimestamp(debut, timezone.utc).isoformat()) if debut else maintenant()
            signaler_echec(verrou.perime["passage"].split(" ")[0], instant_mort,
                           "passage interrompu (PC éteint, fenêtre fermée ou processus tué : aucune erreur enregistrée)")
        except Exception:
            pass
    if a.passage == "ytdlp-profil":
        from donnees import CONFIG_PC_LOCALE, ecrire_atomique
        if not a.profil:
            profs = profils_chrome()
            print("Profils Chrome trouvés sur ce PC :" if profs else "Aucun profil Chrome trouvé.")
            for d, nom, mail in profs:
                print(f'  --profil "{d}"   nom : {nom}   compte : {mail or "(non connecté)"}')
            print('Relancer avec --profil "<dossier>" en choisissant le profil du compte SECONDAIRE.')
            sys.exit(0)
        js = options_js()
        if js is None:
            print("Aucun moteur JavaScript : YouTube n'enverra pas les vidéos. Installer Deno (winget install DenoLand.Deno), "
                  "fermer et rouvrir cmd, puis relancer cette commande.", file=sys.stderr)
            sys.exit(1)
        opts = [*js, "--impersonate", "chrome", "--cookies-from-browser", f"chrome:{a.profil}"]
        vid = (a.video or ["5MI-RLj7FSk"])[0]
        try:
            sortie = Outils({**config["pc"], "yt_dlp_options": opts})._lancer([config["pc"]["yt_dlp"], *opts, "-F", f"https://www.youtube.com/watch?v={vid}"], 120)
        except (RuntimeError, subprocess.TimeoutExpired, OutilAbsent) as e:
            print(f"ÉCHEC avec le profil « {a.profil} » : {str(e)[:200]}\nVérifier : Chrome fermé, profil connecté à YouTube (ouvrir une vidéo).", file=sys.stderr)
            sys.exit(1)
        if not a_format_video(sortie):
            print("ÉCHEC : YouTube ne liste que des vignettes (moteur JavaScript ou cookies insuffisants). Voir « EJS » dans "
                  "https://github.com/yt-dlp/yt-dlp/wiki/EJS", file=sys.stderr)
            sys.exit(1)
        ecrire_atomique(CONFIG_PC_LOCALE, json.dumps({"yt_dlp_options": opts}, ensure_ascii=False, indent=1) + "\n")
        print(f"RÉUSSI. Enregistré dans pc_local.json : {opts}")
        sys.exit(0)
    if a.passage == "ytdlp-test":
        from donnees import CONFIG_PC_LOCALE, ecrire_atomique
        vid = (a.video or ["5MI-RLj7FSk"])[0]
        print(f"Essai des réglages yt-dlp sur {vid} (aucun téléchargement)…", flush=True)
        etat_test = {}
        opts = tester_ytdlp(config["pc"], vid, journal=lambda m: print(m, flush=True), etat=etat_test)
        if opts is None:
            fin_t = pc_pause.declencher(maintenant(), config["pc"].get("pause_antibot_h"))
            print(f"Pause anti-bot enregistrée jusqu'au {pc_pause.texte(fin_t)} : ne lancer aucun yt-dlp d'ici là.", file=sys.stderr)
            print("Aucun réglage ne passe. Pistes : ouvrir YouTube dans Firefox (connecté), mettre à jour yt-dlp "
                  "(py -3 -m pip install -U \"yt-dlp[default,curl-cffi]\"), attendre 1 à 2 h (adresse limitée).", file=sys.stderr)
            sys.exit(1)
        ecrire_atomique(CONFIG_PC_LOCALE, json.dumps({"yt_dlp_options": opts, "sous_titres_actifs": etat_test.get("sous_titres", True)},
                                                     ensure_ascii=False, indent=1) + "\n")
        print(f"Enregistré dans {CONFIG_PC_LOCALE.name} (local au PC, non publié) : {opts}")
        if etat_test.get("sous_titres") is False:
            print("Sous-titres désactivés (YouTube les refuse à cette adresse) : les passages liront les images des vidéos. "
                  "Relancer ce test dans quelques jours pour les réactiver.")
        if pc_pause.lever():
            print("Pause anti-bot levée : l'adresse est libre, les passages peuvent reprendre.")
        sys.exit(0)
    if a.passage == "builds" and not a.ignorer_pause:
        fin_b = pc_pause.jusqu_a(maintenant())
        if fin_b:
            print(f"Pause anti-bot jusqu'au {pc_pause.texte(fin_b)} : les builds ont besoin d'images YouTube, rien n'est lancé "
                  f"(sinon les builds existants seraient écrasés). Relancer après, ou avec --ignorer-pause si le test anti-bot a réussi.", file=sys.stderr)
            sys.exit(0)
    if a.passage == "builds" and a.video:          # essai sur une vidéo hors classement : `--video ID [--mode bot]`
        import builds as B
        import composition
        cfg2 = B.charger_config()
        b = B.build_essai(a.video[0], a.mode or "bot", cfg=cfg2, fournisseur=composition.fournisseur_pc(Outils(config["pc"]), cfg2, lambda m: print(m, flush=True), (RACINE / "logs" / "ocr") if a.garder_ocr else None))
        sortie = RACINE / "docs" / "essais" / "builds"
        sortie.mkdir(parents=True, exist_ok=True)
        (sortie / f"{a.video[0]}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
        if a.garder_ocr:       # textes complets des écrans hors composition (stats, statues, fiche…) : publiés avec le JSON, plus de collage
            dossier_ocr = sortie / f"{a.video[0]}_ocr"
            for f in [*(RACINE / "logs" / "ocr").glob(f"{a.video[0]}_hors-compo_*.*"), *(RACINE / "logs" / "ocr").glob(f"{a.video[0]}_compo_*.jpg")]:
                if f.suffix in (".txt", ".jpg"):
                    dossier_ocr.mkdir(parents=True, exist_ok=True)
                    (dossier_ocr / f.name).write_bytes(f.read_bytes())
        print(f"{b['status']} — {b['counts']} — {b['notes']}")
        if not a.no_git:
            try:
                Git().pousser_chemin(f"essai: build {a.video[0]}", "docs/essais/builds")
                print("Essai publié dans docs/essais/builds.")
            except GitErreur as e:
                print(f"ERREUR publication : {e}", file=sys.stderr)
        sys.exit(0)
    if a.passage == "builds":
        try:
            semaine = a.semaine or id_semaine(maintenant())
            n = passage_builds(semaine, Outils(config["pc"]), None if a.no_git else Git(), journal=lambda m: print(m, flush=True), force=a.refaire,
                               reseau=reseau)
            from collections import Counter
            print(f"Semaine {semaine} : {len(n)} build(s) — {dict(Counter(b['status'] for b in n))}")
        except GitErreur as e:
            print(f"ERREUR git : {e}", file=sys.stderr)
            sys.exit(1)
        sys.exit(0)
    prioritaires = []
    if a.passage == "daily" and not a.video and not a.publier_essai:      # 08/12 : vidéos prioritaires lues d'office (verrou, jeton YouTube, anti-bot et barre « sûr » inchangés)
        try:
            if not a.no_git:
                Git().tirer()
            prioritaires = pc_prioritaires.a_lire(Donnees().lire(pc_prioritaires.LUES, {}), auto=Donnees().lire(pc_prioritaires.AUTO, {}))
        except Exception as e:
            print(f"Vidéos prioritaires ignorées : {e}", file=sys.stderr)
    if prioritaires:
        print(f"Vidéos prioritaires à lire d'abord : {', '.join(prioritaires)}", flush=True)
        ancien = getattr(reseau, "toute_la_file", False) if reseau else False
        if reseau:
            reseau.toute_la_file = True
        try:
            lancer(a.passage, parse_iso(a.maintenant) if a.maintenant else maintenant(), config=config,
                   git=None if a.no_git else Git(), maximum=a.max, seulement=set(prioritaires), refaire=True, relance=a.relance,
                   planifie=a.planifie, ignorer_pause=a.ignorer_pause, reseau=reseau, journal=lambda m: print(m, flush=True),
                   dormir=time.sleep, ocr_debug=RACINE / "logs" / "ocr")
            d_ = Donnees()
            faites = pc_prioritaires.terminees(prioritaires, d_.processed())
            if faites:
                version = pc_prioritaires.lire_config()[0]
                lues = d_.lire(pc_prioritaires.LUES, {})
                lues.update({v: version for v in faites})
                d_.ecrire(pc_prioritaires.LUES, lues)
                print(f"Vidéos prioritaires lues : {', '.join(faites)}", flush=True)
                if not a.no_git:
                    Git().pousser("priorité: vidéos prioritaires lues")
            reste = [v for v in prioritaires if v not in faites]
            if reste:
                print(f"Vidéos prioritaires pas finies (anti-bot, autre PC…) : {', '.join(reste)} : reprises au prochain passage.", flush=True)
        except Exception as e:      # jamais bloquant : le passage normal continue
            print(f"Vidéos prioritaires : échec ({type(e).__name__} : {str(e)[:200]}), passage normal poursuivi.", file=sys.stderr)
        finally:
            if reseau:
                reseau.toute_la_file = ancien
    if a.resolution:
        config["pc"]["images"]["format_video"] = f"bv*[height<={a.resolution}]/b[height<={a.resolution}]"
        config["pc"]["images"]["tri_video"] = f"res:{a.resolution}"
    try:
        r = lancer(a.passage, parse_iso(a.maintenant) if a.maintenant else maintenant(), config=config,
                   git=None if a.no_git else Git(), whisper=a.whisper, maximum=a.max, seulement=set(a.video or []), refaire=a.refaire, relance=a.relance, planifie=a.planifie, ignorer_pause=a.ignorer_pause, reseau=reseau,
                   journal=lambda m: print(m, flush=True), dormir=time.sleep,
                   ocr_debug=(RACINE / "logs" / "ocr") if (a.garder_ocr or a.publier_essai) else None)
    except GitErreur as e:
        print(f"ERREUR git : {e}\nPassage interrompu (conflit ou réseau) : relancer plus tard.", file=sys.stderr)
        _echec_bloc(a, f"git : {str(e)[:250]}")
        sys.exit(1)
    except JsonAbime as e:
        print(f"ERREUR fichier de données : {e}\nVérifier : py -3 pipeline\\verifier_json.py", file=sys.stderr)
        _echec_bloc(a, f"fichier de données abîmé : {str(e)[:250]}")
        sys.exit(1)
    except Exception as e:        # crash : tracé dans logs\pc.log, signalé en tête du rapport
        import traceback
        traceback.print_exc()
        if isinstance(e, ImportError) and not a.no_git and pc_reparer.peut_relancer():
            # 05/12 : code mélangé entre deux versions -> code remis sur origin/main puis passage relancé une fois (données intactes)
            if pc_reparer.reparer(RACINE, f"crash : {type(e).__name__} : {e}"):
                print("Code remis sur origin/main : passage relancé.", flush=True)
                os.environ[pc_reparer.VARIABLE_RELANCE] = "1"
                sys.stdout.flush()
                verrou.liberer()                   # le passage relancé reprend le verrou
                sys.exit(subprocess.call([sys.executable, *sys.argv]))
        # 11/12 : la cause du crash du 10/12 10:00 n'a laissé aucune trace dans le dépôt (logs\\pc.log est local) : on ajoute l'endroit du plantage
        _fin = traceback.extract_tb(e.__traceback__)[-1:] if e.__traceback__ else []
        _ou = f" [{Path(_fin[0].filename).name}:{_fin[0].lineno} {_fin[0].name}]" if _fin else ""
        _echec_bloc(a, f"crash : {type(e).__name__} : {str(e)[:200]}{_ou}")
        sys.exit(2)
    if a.publier_essai:
        try:
            d_ = Donnees()
            ids = set(a.video or [])
            resume = {"semaine": r["week"], "alertes": r["alertes"],
                      "lectures": [l for l in d_.lectures(r["week"]) if not ids or l["video_id"] in ids],
                      "processed": {v: p for v, p in d_.processed().items() if v in ids}}
            nom = "_resume.json"
            if len(ids) > 1 or a.resolution:
                nom = f"_resume_{len(ids)}video{'s' if len(ids) > 1 else ''}{'_' + str(a.resolution) + 'p' if a.resolution else ''}.json"
                resume["bilan"] = bilan_essai(d_, r["week"], ids, config)
            noms = publier_essai(Outils(config["pc"]), RACINE / "logs" / "ocr", RACINE / "docs" / "essais" / "ocr", Git(),
                                 maximum=(a.images_par_video or (6 if len(ids) > 3 else 8)), resume=resume, nom_resume=nom)
            print(f"Essai publié dans docs/essais/ocr : {len(noms)} fichier(s).")
        except (GitErreur, OutilAbsent, OSError, RuntimeError) as e:
            print(f"ERREUR publication de l'essai : {e}", file=sys.stderr)
    if not a.publier_essai:
        d_ = Donnees()
        publier_diagnostic_auto(config, lambda ids: {"semaine": r["week"], "alertes": r["alertes"],
                                                     "lectures": [l for l in d_.lectures(r["week"]) if l["video_id"] in ids],
                                                     "processed": {v: p for v, p in d_.processed().items() if v in ids}},
                                None if a.no_git else Git())
    print(f"Semaine {r['week']} : {r['traitees']} vidéo(s) traitée(s).")
    for x in r["alertes"]:
        print("-", x)
    if a.passage == "daily" and not a.no_git and not a.video and not a.publier_essai and reseau is not None:
        builds_automatiques(reseau, config, r["week"])
