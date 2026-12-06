"""Battement de l'écran (06/12) : un outil long écrit « en cours » au journal ; rien avec des outils simulés."""
import subprocess, sys, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pc


class Battement(unittest.TestCase):
    def test_ecrit_pendant_un_outil_long(self):
        o = pc.Outils({})
        lignes = []
        o.journal = lignes.append
        with o._battement(["yt-dlp"], pas_s=0.1):
            time.sleep(0.45)
        self.assertGreaterEqual(len(lignes), 2)
        self.assertIn("yt-dlp en cours", lignes[0])

    def test_rien_avec_outils_simules(self):
        o = pc.Outils({}, executer=lambda *a, **k: None)
        lignes = []
        o.journal = lignes.append
        with o._battement(["yt-dlp"], pas_s=0.05):
            time.sleep(0.2)
        self.assertEqual(lignes, [])


if __name__ == "__main__":
    unittest.main()
