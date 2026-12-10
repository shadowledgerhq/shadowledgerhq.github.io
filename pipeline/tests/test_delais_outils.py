"""09/12 : arbre de processus tué au délai, 2e essai des ffmpeg d'une image, délai de téléchargement proportionnel."""
import os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pc


class TestArbre(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "POSIX")
    def test_enfant_tue_au_delai(self):
        with tempfile.TemporaryDirectory() as d:
            marque = Path(d) / "vivant"
            # le parent lance un enfant qui écrit un fichier après 3 s, puis attend
            code = f"import subprocess,time;subprocess.Popen(['sh','-c','sleep 3; touch {marque}']);time.sleep(30)"
            t0 = time.time()
            with self.assertRaises(subprocess.TimeoutExpired):
                pc.lancer_arbre([sys.executable, "-c", code], timeout=1)
            self.assertLess(time.time() - t0, 10)
            time.sleep(4)
            self.assertFalse(marque.exists(), "l'enfant aurait dû être tué avec le parent")

    def test_resultat_normal(self):
        r = pc.lancer_arbre([sys.executable, "-c", "print('ok')"], timeout=20)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "ok"))


class FauxRun:
    def __init__(self, delais_a_depasser=0):
        self.appels, self.restant = [], delais_a_depasser

    def __call__(self, cmd, **kw):
        self.appels.append((cmd, kw["timeout"]))
        if self.restant:
            self.restant -= 1
            raise subprocess.TimeoutExpired(cmd, kw["timeout"])
        return subprocess.CompletedProcess(cmd, 0, "", "")


class TestImageCourte(unittest.TestCase):
    def cfg(self):
        return {"images": {"ffmpeg": "ffmpeg"}}

    def test_deuxieme_essai_apres_timeout(self):
        run = FauxRun(1)
        o = pc.Outils(self.cfg(), executer=run)
        o.journal = lambda m: None
        o.reduire("a.png", 1600)
        self.assertEqual([t for _, t in run.appels], [60, 180])

    def test_echec_apres_deux_timeouts(self):
        o = pc.Outils(self.cfg(), executer=FauxRun(2))
        o.journal = lambda m: None
        with self.assertRaises(subprocess.TimeoutExpired):
            o.reduire("a.png", 1600)


class TestDelaiTelechargement(unittest.TestCase):
    def delai(self, duree):
        run = FauxRun()
        o = pc.Outils({"yt_dlp": "yt-dlp", "images": {"format_video": "b", "ffmpeg": "ffmpeg"}}, executer=run)
        o.duree_min = duree
        with tempfile.TemporaryDirectory() as d:
            try:
                o.telecharger("abc", d)
            except RuntimeError:
                pass          # aucun fichier produit : sans importance ici
        return run.appels[0][1]

    def test_court(self):
        self.assertEqual(self.delai(5.85), 1002)

    def test_plafond_et_inconnu(self):
        self.assertEqual(self.delai(120), 1800)
        self.assertEqual(self.delai(None), 1800)

    def test_anti_etranglement_dans_le_telechargement(self):
        run = FauxRun()
        o = pc.Outils({"yt_dlp": "yt-dlp", "images": {"format_video": "b", "ffmpeg": "ffmpeg"}}, executer=run)
        with tempfile.TemporaryDirectory() as d:
            try:
                o.telecharger("abc", d)
            except RuntimeError:
                pass
        cmd = run.appels[0][0]
        self.assertIn("--throttled-rate", cmd)
        self.assertIn("--http-chunk-size", cmd)

    def test_socket_timeout_dans_politesse(self):
        self.assertIn("--socket-timeout", pc.POLITESSE_DEFAUT)


class TestUptime(unittest.TestCase):
    def test_uptime_lisible_ou_none(self):
        u = pc.uptime_h()
        self.assertTrue(u is None or u >= 0)


if __name__ == "__main__":
    unittest.main()
