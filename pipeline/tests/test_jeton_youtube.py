"""Jeton YouTube entre PC (05/12, anti-bot) : un seul PC appelle yt-dlp à la fois ; anti-bot signalé à tout le réseau."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc
import pc_reseau
from test_pc_reseau import monde


def avancer(h):
    def dormir(s):
        h.t += s
    return dormir


def test_jeton_serialise_et_espace():
    perso, lycee, h = monde()
    lycee.dormir = perso.dormir = avancer(h)
    lycee.attente_s = 200
    with perso.jeton_youtube():
        assert perso.etat_youtube()[:2] == ("en_cours", "pc-perso")
        with pytest.raises(pc_reseau.YoutubeOccupe, match="occupé par pc-perso"):
            with lycee.jeton_youtube():
                pass
    etat = lycee.etat_youtube()
    assert etat[:2] == ("pause", "pc-perso") and 0 < etat[2] <= 240
    lycee.attente_s = 900
    t0 = h.t
    with lycee.jeton_youtube():                  # attend la fin de l'espacement, puis prend le jeton
        assert lycee.etat_youtube()[:2] == ("en_cours", "pc-lycee")
    assert 0 < h.t - t0 <= 242


def test_la_pause_vaut_aussi_pour_le_pc_qui_vient_d_appeler():
    """26/12 : le lycée enchaînait 5 téléchargements en 17 min (sa propre pause était ignorée), puis anti-bot."""
    perso, _, h = monde()
    perso.dormir = avancer(h)
    with perso.jeton_youtube():
        pass
    t0 = h.t
    with perso.jeton_youtube():
        pass
    assert 239 <= h.t - t0 <= 242


def test_antibot_signale_au_reseau():
    perso, lycee, h = monde()
    with pytest.raises(RuntimeError):
        with perso.jeton_youtube():
            raise RuntimeError("yt-dlp code 1 : ERROR: Sign in to confirm you're not a bot")
    assert perso.etat_youtube()[:2] == ("antibot", "pc-perso")
    with pytest.raises(pc_reseau.YoutubeOccupe, match="anti-bot signalé par pc-perso"):
        with lycee.jeton_youtube():
            pass
    h.t += 91 * 60                                 # pause réseau finie (90 min par défaut)
    with lycee.jeton_youtube():
        pass


def test_429_sous_titres_non_signale():
    perso, _, _ = monde()
    with pytest.raises(RuntimeError):
        with perso.jeton_youtube(signaler=False):
            raise RuntimeError("HTTP Error 429: Too Many Requests")
    assert perso.etat_youtube()[0] == "pause"


def test_imbrique_un_seul_jeton():
    perso, lycee, _ = monde()
    with perso.jeton_youtube():
        with perso.jeton_youtube():
            pass
        assert perso.etat_youtube()[0] == "en_cours"
    assert perso.etat_youtube()[0] == "pause"


def test_outils_appel_poli_sous_jeton():
    appels, jetons = [], []

    class R:
        returncode, stdout, stderr = 0, "", ""

    def executer(cmd, **kw):
        appels.append(cmd)
        return R()

    from contextlib import contextmanager

    @contextmanager
    def jeton(journal, signaler=True):
        jetons.append(signaler)
        yield

    o = pc.Outils({"yt_dlp": "yt-dlp", "yt_dlp_options": ["--impersonate", "chrome"], "images": {"format_video": "b"}}, executer)
    o.jeton = jeton
    o.hauteurs("abc")
    assert jetons == [True]
    assert appels[0][:3] == ["yt-dlp", "--impersonate", "chrome"] and "--sleep-requests" in appels[0] and "--retries" in appels[0]


def test_nature_blocage():
    assert "not a bot" in pc.nature_blocage(RuntimeError("Sign in to confirm you're not a bot"))
    assert "429" in pc.nature_blocage(RuntimeError("HTTP Error 429: Too Many Requests"))
