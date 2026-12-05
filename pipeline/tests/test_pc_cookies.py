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


def test_firefox_detecte_par_son_profil_et_cookies_en_premier():
    import pc
    app = Path(tempfile.mkdtemp())
    (app / "Mozilla/Firefox/Profiles/x.default").mkdir(parents=True)
    (app / "Mozilla/Firefox/Profiles/x.default/cookies.sqlite").write_bytes(b"")
    assert pc_cookies.firefox_installe(str(app)) is True
    noms = [n for n, _ in pc.strategies_ytdlp(False, ["/p/x.default"])]
    assert noms[0] == "cookies de firefox" and noms[-1] == "imitation de Chrome"
    assert [n for n, _ in pc.strategies_ytdlp(False)][0] == "réglages par défaut"
