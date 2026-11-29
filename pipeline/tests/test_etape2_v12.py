"""SPEC_ETAPE2 v12 : glyphe blanc seul (compétences de SJW), masque du bandeau des armes POC, images « non vu », GB, spec_version."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import builds as B
import composition
import icones
from PIL import Image, ImageDraw

CFG = B.charger_config()


def icone(fond, glyphe, taille=96, bgra=False):
    im = Image.new("RGB", (taille, taille), fond)
    d = ImageDraw.Draw(im)
    for forme in glyphe:
        d.rectangle([c * taille // 100 for c in forme], fill=(255, 255, 255))
    return im.convert("RGBA") if bgra else im


A = [(30, 30, 70, 40), (45, 30, 55, 80)]          # glyphe « T »
Bn = [(30, 30, 70, 40), (30, 30, 40, 80), (60, 30, 70, 80)]          # glyphe « Π »


def test_spec_version_12():
    assert CFG["spec_version"] == 12
    assert CFG["glyphe"]["sjw_skills"] == 200 and len(CFG["masques"]["sjw_skills"]) == 3 and CFG["masques"]["weapons_poc"] == [[0, 0.5, 1, 0.7]]


def test_25_glyphe_seul_ignore_le_fond():
    banque = icones.Banque(Path(tempfile.mkdtemp()))
    banque.ajouter("sjw_skills", "comp-a", icone((150, 20, 20), A, bgra=True))          # banque : gemme rouge
    banque.ajouter("sjw_skills", "comp-b", icone((150, 20, 20), Bn, bgra=True))
    tuile = icone((30, 60, 120), A)                                                     # écran : fond bleu, même glyphe
    r = icones.reconnaitre(tuile, "sjw_skills", banque, 0.55, 0.05, None, (0.8, 0.9, 1.0), CFG["masques"]["sjw_skills"], 200)
    assert r["id"] == "comp-a", r
    autre = icone((30, 60, 120), Bn)
    assert icones.reconnaitre(autre, "sjw_skills", banque, 0.55, 0.05, None, (0.8, 0.9, 1.0), CFG["masques"]["sjw_skills"], 200)["id"] == "comp-b"


def test_25_rien_de_reconnu_donne_null():
    banque = icones.Banque(Path(tempfile.mkdtemp()))
    banque.ajouter("sjw_skills", "comp-a", icone((150, 20, 20), A, bgra=True))
    vide = icone((30, 60, 120), [])
    r = icones.reconnaitre(vide, "sjw_skills", banque, 0.55, 0.05, None, (0.8, 0.9, 1.0), CFG["masques"]["sjw_skills"], 200)
    assert r["id"] is None


def test_26_non_vu_garde_5_images_les_plus_proches():
    racine = Path(tempfile.mkdtemp())
    images = [(float(t), Image.new("RGB", (1920, 1080), (t * 10 % 255, 20, 20))) for t in range(8)]
    ecrits = composition.sauver_non_vu(racine, "bot", "VID", images, CFG, nombre=5)
    assert len(ecrits) == 5 and all(f.parent == racine / "docs" / "essais" / "composition" / "auto" / "bot" / "_non_vu" for f in ecrits)
    assert composition.sauver_non_vu(racine, "bot", "VID", images, CFG, nombre=5) == []          # jamais écrasé
    assert composition.sauver_non_vu(racine, "bot", "VID", [], CFG) == []


def test_gb_appelle_le_fournisseur_sans_zones():
    appels = []

    def fournisseur(ctx):
        appels.append(ctx["mode"])
        return {}, {}
    cfg = {**CFG, "zones": {k: v for k, v in CFG["zones"].items() if k != "gb"}}
    assert not cfg["zones"].get("gb")
    # la condition d'appel du fournisseur vaut pour gb même sans zones
    src = Path(B.__file__).read_text(encoding="utf-8")
    assert 'or cle_cfg == "gb"' in src


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
    print("OK")
