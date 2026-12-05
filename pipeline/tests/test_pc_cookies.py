import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc_cookies


def test_profil_connecte_ou_non():
    app = Path(tempfile.mkdtemp())
    prof = app / "Mozilla/Firefox/Profiles/x.default"
    prof.mkdir(parents=True)
    con = sqlite3.connect(prof / "cookies.sqlite")
    con.execute("create table moz_cookies (host text, name text)")
    con.commit()
    assert pc_cookies.connecte_youtube(prof / "cookies.sqlite") is False
    con.execute("insert into moz_cookies values ('.youtube.com','LOGIN_INFO')")
    con.commit(); con.close()
    assert pc_cookies.connecte_youtube(prof / "cookies.sqlite") is True
    lignes, ok = pc_cookies.diagnostic({}, appdata=str(app))
    assert not ok and any("Réglage yt-dlp enregistré : NON" in l for l in lignes) and any("connecté) : OUI" in l for l in lignes)
