"""05/12 (pc-lycee, qXP0zbsJjxw) : sonde `yt-dlp -F` du diagnostic et message d'erreur de yt-dlp."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pc
from donnees import charger_config

BOT = ("ERROR: [youtube] qXP0zbsJjxw: Sign in to confirm you're not a bot. Use --cookies-from-browser or --cookies for the "
       "authentication. See  https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp  for how to manually pass "
       "cookies. Also see  https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies  for tips on effectively "
       "exporting YouTube cookies")


class Faux:
    def __init__(self, sonde=None):
        self.sonde, self.appels = sonde, []

    def hauteurs(self, vid):
        self.appels.append("F")
        if self.sonde:
            raise RuntimeError(f"yt-dlp code 1 : {pc.message_erreur(self.sonde)}")
        return [720]

    def telecharger(self, vid, dossier):
        self.appels.append("dl")
        raise RuntimeError("arrêt du test")


def _lancer(o, etat):
    config = charger_config()
    meta = {"duration": "PT10M", "title": "96.3 T Dark team (Guild Boss)", "mode_guess": ["gb"]}
    with tempfile.TemporaryDirectory() as tmp:
        return pc.traiter_images("qXP0zbsJjxw", meta, o, config, [], etat, "2026-12-05", ocr_debug=Path(tmp))


def test_antibot_sur_la_sonde_arrete_la_video():
    o = Faux(sonde=BOT)
    _, msg, antibot = _lancer(o, {"ecran_jeu": True})
    assert antibot is True and o.appels == ["F"]                  # pas de téléchargement après l'anti-bot
    assert "not a bot" in msg


def test_sonde_sautee_si_formats_deja_connus():
    o = Faux()
    _lancer(o, {"ecran_jeu": True, "hauteurs": [720, 1080]})
    assert o.appels == ["dl"]


def test_message_erreur_garde_la_cause():
    m = pc.message_erreur("WARNING: x\n" + BOT + "\n")
    assert m.startswith("ERROR: [youtube] qXP0zbsJjxw: Sign in to confirm you're not a bot") and pc.est_429(m)
    assert pc.message_erreur("rien\n" + "z" * 300) == "z" * 200
