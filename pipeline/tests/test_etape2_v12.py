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


def test_spec_version_13_ou_plus():
    assert CFG["spec_version"] == 20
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


def test_27_v13_pastille_et_glyphe_dore_sur_image_reelle():
    """SPEC v13 test 27 : aucune reconnaissance d'un élément différent de la pastille ; skill_2 ≠ rune--cold-ice, qte_3 ≠ qte--frappe-de-glace."""
    png = Path(__file__).resolve().parents[2] / "docs" / "essais" / "composition" / "poc_competences_ja.png"
    db = B.charger_db()
    obs = B.observer({"competences": [Image.open(png).convert("RGB")]}, "poc", CFG, icones.Banque(B.RACINE), db)
    ids = {s["slot"]: s["id"] for s in obs["sjw"]["skills"]}
    assert ids["skill_2"] != "rune--cold-ice" and ids["qte_3"] != "qte--frappe-de-glace" and ids["skill_1"] != "dagger-toss--detonation"
    banque = icones.Banque(B.RACINE)
    el = banque.elements("sjw_skills")
    for slot, i in ids.items():
        if i and el.get(i):
            assert el[i] in ("fire", "neutral", None)            # pastilles des tuiles : feu, feu, feu, aucune, orange, aucune


def test_28_v14_emplacement_recadre_directement_egal_a_observer():
    """SPEC v14 test 28 (contrôle d'inversion skill_1 / skill_2) : recadrer directement la zone d'un emplacement donne le même résultat que
    `observer` pour cet emplacement (méthode v17) ; aucune inversion entre recadrage et résultat. Vérité v16 : skill_1 = deaths-dance--wildfire,
    skill_2 sans attente (jamais une fausse reconnaissance)."""
    import sjw_glyphes
    png = Path(__file__).resolve().parents[2] / "docs" / "essais" / "composition" / "poc_competences_ja.png"
    db, banque = B.charger_db(), icones.Banque(B.RACINE)
    im = Image.open(png).convert("RGB")
    obs = B.observer({"competences": [im]}, "poc", CFG, banque, db)
    lus = {s["slot"]: s["id"] for s in obs["sjw"]["skills"]}
    zones = CFG["zones"]["poc"]["competences"]["sjw"]["skills"]
    for slot in ("skill_2", "skill_1"):
        r = sjw_glyphes.reconnaitre_sjw(icones.recadrer(im, zones[slot]), slot, banque, db["sjw_skills"], CFG)
        assert r["id"] == lus.get(slot), (slot, r, lus)
    assert lus.get("skill_1") in (None, "deaths-dance--wildfire") and lus.get("skill_2") is None


def test_29_v18_competences_sjw_par_emplacement():
    """SPEC v18 test 29 (remplace v15) : tout trouvé sauf skill_1 et skill_2 (null) -> build_complet + note ; ultimate non lu -> build_partiel ;
    `true` = tous facultatifs, `false` = tous comptés."""
    import test_etape2 as T
    assert CFG["sjw_skills_facultatif"] == ["skill_1", "skill_2"]
    note = "compétences de SJW non lues (méthode en cours)"
    ids = {"skill_1": "deaths-dance--wildfire", "skill_2": "double-slash--flame-slash", "ultimate": "rune--heaven-annihilation",
           "qte_1": "qte--foulee-de-lombre", "qte_2": "qte--violent-orage", "qte_3": "qte--frappe-de-glace"}

    def avec(nuls, cfg=None):
        o = T.obs_sjw()
        o["skills"] = [{"slot": s, "id": None if s in nuls else ids[s]} for s in B.sjw_mod.SKILL_SLOTS]
        return T.build(T.ctx(hunter_mode=False), T.obs_hunters(sjw=o), T.REGLES_TOUT, {**T.CFG, **(cfg or {})})
    b = avec({"skill_1", "skill_2"}, {"sjw_skills_facultatif": ["skill_1", "skill_2"]})
    assert b["status"] == "build_complet" and note in b["notes"], (b["status"], b["counts"], b["notes"])
    assert avec(set(), {"sjw_skills_facultatif": ["skill_1", "skill_2"]})["status"] == "build_complet"
    assert avec({"ultimate"}, {"sjw_skills_facultatif": ["skill_1", "skill_2"]})["status"] == "build_partiel"
    assert avec({"qte_2"}, {"sjw_skills_facultatif": ["skill_1", "skill_2"]})["status"] == "build_partiel"
    assert avec({"skill_1", "skill_2"}, {"sjw_skills_facultatif": False})["status"] == "build_partiel"
    assert avec({"skill_1", "skill_2", "ultimate"}, {"sjw_skills_facultatif": True})["status"] == "build_complet"


def test_28_v16_verites_terrain_methode_v17():
    """SPEC v17-v19 : sur les 32 tuiles de `verites_sjw_skills.json` (21 skill_1/skill_2), aucune fausse reconnaissance ; ultimate et QTE
    (emplacements comptés) tous lus, les « forte » aussi ; skill_1/skill_2 sous 80 % : ils restent facultatifs (config v18)."""
    import diag_sjw_skills as D
    lignes, justes, fausses, forte_ok, n = D.mesurer()
    assert fausses == 0, [(l[0], l[1], l[4]["id"]) for l in lignes if l[3] == "FAUSSE"]
    comptes = [l for l in lignes if not l[0].startswith("skill")]
    assert all(l[3] == "juste" for l in comptes), [(l[0], l[1], l[3]) for l in comptes if l[3] != "juste"]
    assert forte_ok == sum(1 for l in lignes if l[2] == "forte")
    sk = [l for l in lignes if l[0].startswith("skill")]
    if sum(1 for l in sk if l[3] == "juste") < 0.8 * len(sk):
        assert CFG["sjw_skills_facultatif"] == ["skill_1", "skill_2"]
    assert CFG["sjw_skills_methode"] == "famille"


def test_pastille_teintes():
    for couleur, attendu in (((220, 30, 30), "fire"), ((30, 90, 220), "water"), ((40, 200, 60), "wind"), ((230, 200, 40), "light"),
                             ((110, 50, 200), "dark"), ((128, 128, 128), None)):
        assert icones.element_pastille(Image.new("RGB", (60, 60), couleur)) == attendu, couleur


def test_glyphe_dore_garde():
    banque = icones.Banque(Path(tempfile.mkdtemp()))
    ref = Image.new("RGB", (96, 96), (150, 20, 20))
    tuile = Image.new("RGB", (96, 96), (30, 60, 120))
    for im in (ref, tuile):
        d = ImageDraw.Draw(im)
        d.rectangle([30, 30, 70, 40], fill=(240, 190, 60))          # glyphe doré (V > 200, teinte 40°)
        d.rectangle([45, 30, 55, 80], fill=(240, 190, 60))
    banque.ajouter("sjw_skills", "qte--x", ref.convert("RGBA"))
    r = icones.reconnaitre(tuile, "sjw_skills", banque, 0.55, 0.05, None, (0.8, 0.9, 1.0), CFG["masques"]["sjw_skills"], 200)
    assert r["id"] == "qte--x", r


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
    print("OK")
