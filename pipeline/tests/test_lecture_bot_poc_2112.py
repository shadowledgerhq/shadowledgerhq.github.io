"""21/12 : écran RESULT du BOT lu par gabarits, client coréen, vagues de relecture, autre mode exclu du GB, client français."""
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline"))
cv2 = pytest.importorskip("cv2")
import chrono_gabarits
import ocr_ecrans
import pc_rejets
import relectures
import tri1
from donnees import charger_config

CONFIG = charger_config()
COREEN = sorted((RACINE / "docs/essais/ocr").glob("WiLHSN13pFk_*_gb_results_partiel.jpg"))
JAPONAIS = RACINE / "docs/essais/composition/bot_results_sans_sjw_ja.png"
STRICT = re.compile(r"\d\d:\d\d\.\d{3}")


def _croissantes(lu):
    vals = [v[0] for v in lu["phases"] if v]
    assert len(vals) == 3 and all(STRICT.fullmatch(v) for v in vals) and vals == sorted(vals)
    return vals


def test_gabarits_client_coreen():
    lu = chrono_gabarits.lire_image(COREEN[0], CONFIG)
    assert _croissantes(lu)[-1] == "00:13.227"
    assert "00:13" in lu["temps_jeu"][0]


def test_gabarits_client_japonais():
    _croissantes(chrono_gabarits.lire_image(JAPONAIS, CONFIG))
    assert chrono_gabarits.ressemble(JAPONAIS, CONFIG)


def test_ressemble_refuse_un_ecran_gb():
    gb = sorted((RACINE / "docs/essais/ocr").glob("*_gb_results.jpg"))[:3]
    assert gb and not any(chrono_gabarits.ressemble(f, CONFIG) for f in gb)


def test_yt_dlp_resolution_du_petit_cote():
    assert CONFIG["pc"]["images"]["tri_video"] == "res:1080"


def test_autre_mode_seulement_sans_mode_classe():
    titre = "CLASH OF MEMORIES Stages 1-10 Clear! | Solo Leveling: Arise"
    assert tri1.mot_autre_mode(titre, CONFIG) == "clash of memories"
    assert tri1.mot_autre_mode("Clash of Memories + Guild Boss 200 RC", CONFIG) is None
    assert tri1.mot_autre_mode("Guild Boss 200 RC", CONFIG) is None


def test_autre_mode_rejete_meme_deja_lue(tmp_path):
    class D:
        ecrits = {}
        def rejected(self, w): return []
        def videos(self, w): return {"v": {"title": "Clash of Memories Stages 1-10"}}
        def ecrire(self, f, x): self.ecrits[f] = x
    p = {"v": {"week": "S", "status": "en_cours", "pc_needed": False, "last_tri": 4, "channel_id": "c", "published_at": "2026-12-19T12:00:01Z",
               "modes": ["gb"], "pc": {"tri4": "fait"}}}
    d = D()
    reste, r = pc_rejets.regle_sous_titres(d, "S", p, d.videos("S"), [{"video_id": "v", "mode": "gb", "score": 247}], CONFIG, "2026-12-21")
    assert reste == [] and r["rejets"] == 1 and p["v"]["status"] == "rejete"
    assert d.ecrits["rejected/S.json"][0]["reason"] == "hors_sujet_titre"


def test_hud_francais():
    texte = "Points 40.025.654.916.165\nQuantité de rage du boss x162\nÉquipe A"
    assert ocr_ecrans.langue_hud(texte, CONFIG)
    rage = next(r for langue, _, r, *_ in ocr_ecrans.libelles_hud(CONFIG) if langue == "fr")
    assert re.search(rage, ocr_ecrans.sans_accents(texte).lower())
    assert "Reine des fourmis" in CONFIG["gb"]["boss_noms"]


def test_vagues_de_relecture():
    videos = [{"id": f"a{i}", "semaine": "S"} for i in range(4)] + [{"id": "b", "semaine": "S", "vague": 2}]
    lues = {f"a{i}": {"relecture_manuelle": 9, "status": "en_cours", "pc": {"tri4": "a_faire"}} for i in range(4)}
    b = videos[-1]
    assert not relectures.vague_ouverte(b, videos, lues, 9)
    for i in range(2):
        lues[f"a{i}"].update(status="termine", pc={"tri4": "fait"})
    assert relectures.vague_ouverte(b, videos, lues, 9)
    assert relectures.vague_ouverte(videos[0], videos, lues, 9)
    assert not relectures.vague_ouverte(b, videos, {f"a{i}": {"status": "termine"} for i in range(4)}, 9)


def test_ligne_bot_jamais_sure_sur_le_moins_bon_temps():
    import classement
    run = {"channel_id": "c", "score": 18.952}
    l = {"video_id": "v", "mode": "bot", "channel_id": "c", "confidence": "a_verifier", "score": 12.98, "detail": {"phases": [3.117, 6.236, 12.98], "play_time": 12}}
    assert classement.bot_meilleur_non_confirme(run, [l])["score"] == 12.98
    assert classement.bot_meilleur_non_confirme(run, [{**l, "detail": {**l["detail"], "play_time": 20}}]) is None      # valeur mal lue
    assert classement.bot_meilleur_non_confirme(run, [{**l, "confidence": "sur"}]) is None
    assert classement.bot_meilleur_non_confirme(run, [{**l, "channel_id": "x"}]) is None


def test_short_jamais_reduit_sous_720_de_large(tmp_path):
    import shutil
    import subprocess
    import pc
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg absent")
    for taille, attendu in (("1080x1920", (720, 1280)), ("1920x1080", (1280, 720))):
        d = tmp_path / taille
        d.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=s={taille}:d=2:r=2", str(d / "v.mkv")], check=True)
        t, png = pc.Outils(CONFIG["pc"]).images(d / "v.mkv", [(0, 1, 1)], str(d), hauteur=720)[0]
        h, w = cv2.imread(str(png)).shape[:2]
        assert (w, h) == attendu


def test_cache_remplace_l_ancien_format(tmp_path):
    import pc_cache
    c = pc_cache.Cache({"dossier": str(tmp_path / "cache")}, tmp_path)
    for ext in ("mp4", "webm"):
        (tmp_path / f"v.{ext}").write_bytes(b"x")
        c.ranger_video(tmp_path / f"v.{ext}", "v", "f")
    assert c.video("v", "f").suffix == ".webm"


def test_relecture_d_une_seule_video():
    cfg = {"relectures_manuelles": {"version": 19, "videos": [{"id": "a", "semaine": "S", "version": 20}, {"id": "b", "semaine": "S"}]}}
    p = {v: {"week": "S", "status": "termine", "relecture_manuelle": 19, "relecture": "2026-12-22", "pc": {}} for v in "ab"}
    assert relectures.poser_manuelles(None, "S", cfg, p, "2026-12-22") == []
    assert relectures.poser_manuelles(None, "S", cfg, p, "2026-12-23") == [("a", "manuelle")]
    assert relectures.poser_manuelles(None, "S", cfg, p, "2026-12-24") == []
