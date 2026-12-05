"""Diagnostic « cookies YouTube » d'un PC (`pc.py cookies`, affiché par 0_demarrer.bat) : Firefox, connexion à YouTube, moteur JavaScript, réglage enregistré."""
import os
import shutil
import shutil as _sh
import sqlite3
import tempfile
from pathlib import Path

MARQUES = ("SID", "__Secure-1PSID", "__Secure-3PSID", "LOGIN_INFO", "SAPISID")


def firefox_installe(appdata=None):
    """Firefox présent ? PATH, Program Files, AppData\\Local, registre Windows (App Paths), ou un profil dans %APPDATA% (preuve suffisante)."""
    if shutil.which("firefox"):
        return True
    bases = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    if any(p and (Path(p) / "Mozilla Firefox" / "firefox.exe").exists() for p in bases):
        return True
    if any(p and (Path(p) / "Programs" / "Mozilla Firefox" / "firefox.exe").exists() for p in [os.environ.get("LOCALAPPDATA")]):
        return True
    try:
        import winreg
        for racine in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                winreg.CloseKey(winreg.OpenKey(racine, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\firefox.exe"))
                return True
            except OSError:
                continue
    except ImportError:
        pass
    return bool(profils_firefox(appdata))


def profils_firefox(appdata=None):
    base = appdata or os.environ.get("APPDATA")
    if not base:
        return []
    return sorted((Path(base) / "Mozilla" / "Firefox" / "Profiles").glob("*/cookies.sqlite"))


def connecte_youtube(cookies_sqlite):
    """True si ce profil Firefox a des cookies de session Google/YouTube (copie lue, Firefox peut rester ouvert)."""
    tmp = Path(tempfile.mkdtemp()) / "c.sqlite"
    try:
        _sh.copy(cookies_sqlite, tmp)
        for ext in ("-wal",):
            w = Path(str(cookies_sqlite) + ext)
            if w.exists():
                _sh.copy(w, Path(str(tmp) + ext))
        con = sqlite3.connect(str(tmp))
        try:
            marques = ",".join("?" * len(MARQUES))
            requete = "select count(*) from moz_cookies where (host like '%youtube.com' or host like '%google.com') and name in (" + marques + ")"
            n = con.execute(requete, MARQUES).fetchone()[0]
        finally:
            con.close()
        return n > 0
    except (OSError, sqlite3.Error):
        return False


def diagnostic(cfg_pc, appdata=None):
    """(lignes de texte, tout_ok)."""
    lignes, ok = [], True
    if firefox_installe(appdata):
        lignes.append("Firefox installé : oui")
    else:
        ok = False
        lignes.append("Firefox installé : NON -> installe-le : winget install Mozilla.Firefox")
    profils = profils_firefox(appdata)
    if not profils:
        ok = False
        lignes.append("Profil Firefox : NON trouvé -> ouvre Firefox une fois, puis relance ce fichier")
    elif any(connecte_youtube(p) for p in profils):
        lignes.append("Cookies YouTube trouvés (connecté) : OUI")
    else:
        ok = False
        lignes.append("Cookies YouTube trouvés (connecté) : NON -> ouvre Firefox, va sur youtube.com, connecte-toi, puis relance ce fichier")
    opts = cfg_pc.get("yt_dlp_options") or []
    if "--cookies-from-browser" in opts:
        lignes.append(f"Réglage yt-dlp enregistré : OUI ({opts[opts.index('--cookies-from-browser') + 1]})")
    else:
        ok = False
        lignes.append("Réglage yt-dlp enregistré : NON -> double-clique outils-pc\\5_test_antibot.bat (Firefox connecté à YouTube d'abord)")
    if shutil.which("deno") or shutil.which("node"):
        lignes.append("Moteur JavaScript (Deno/Node) : oui")
    else:
        ok = False
        lignes.append("Moteur JavaScript (Deno/Node) : NON -> winget install DenoLand.Deno, ferme et rouvre la fenêtre")
    return lignes, ok
