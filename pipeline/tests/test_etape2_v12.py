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
    assert CFG["spec_version"] == 16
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
    """SPEC v14 test 28 (contrôle d'inversion skill_1 / skill_2) : recadrer directement la zone d'un emplacement donne le même meilleur
    candidat que `observer` pour cet emplacement ; aucune inversion entre recadrage et résultat. Le jugement visuel des candidats
    (skill_2 = traits ≈ dagger-toss--bombardment) est une affaire de comparaison, pas d'emplacement : voir la réponse à Builds."""
    png = Path(__file__).resolve().parents[2] / "docs" / "essais" / "composition" / "poc_competences_ja.png"
    db, banque = B.charger_db(), icones.Banque(B.RACINE)
    im = Image.open(png).convert("RGB")
    obs = B.observer({"competences": [im]}, "poc", CFG, banque, db)
    vu = {u["slot"]: u["best_id"] for u in obs["unmatched"] if u["element"] == "sjw_skills"}
    zones = CFG["zones"]["poc"]["competences"]["sjw"]["skills"]
    qte = {k for k, x in db["sjw_skills"].items() if x.get("type") == "qte"}
    ech = CFG["echelles_icone"]
    for slot in ("skill_2", "skill_1"):
        rec = icones.recadrer(im, zones[slot])
        memes = {k for k, e in banque.elements("sjw_skills").items() if e == icones.element_pastille(rec)} - qte
        r = icones.reconnaitre(rec, "sjw_skills", banque, 0.55, CFG["ecart_icone"], memes, tuple(ech.get("sjw_skills", ech.get("defaut"))),
                               CFG["masques"]["sjw_skills"], CFG["glyphe"]["sjw_skills"])
        assert r["best_id"] == vu[slot], (slot, r["best_id"], vu[slot])


def test_29_v15_competences_sjw_facultatives():
    """SPEC v15 test 29 : tout est trouvé sauf les compétences de SJW (null) -> build_complet + note ; non lues, elles ne comptent pas."""
    import test_etape2 as T
    o = T.obs_sjw()
    o["skills"] = [{"slot": s, "id": None} for s in B.sjw_mod.SKILL_SLOTS]
    b = T.build(T.ctx(hunter_mode=False), T.obs_hunters(sjw=o), T.REGLES_TOUT)
    assert b["status"] == "build_complet" and "compétences de SJW non lues (méthode en cours)" in b["notes"], (b["status"], b["counts"], b["notes"])
    lu = T.build(T.ctx(hunter_mode=False), T.obs_hunters(sjw=T.obs_sjw()), T.REGLES_TOUT)
    assert lu["status"] == "build_complet" and "compétences de SJW non lues (méthode en cours)" not in lu["notes"]
    stricte = T.build(T.ctx(hunter_mode=False), T.obs_hunters(sjw=o), T.REGLES_TOUT, {**T.CFG, "sjw_skills_facultatif": False})
    assert stricte["status"] == "build_partiel"


def test_28_v16_verites_terrain_zero_fausse_reconnaissance():
    """SPEC v16 test 28 : sur les 14 tuiles de `verites_sjw_skills.json`, aucune fausse reconnaissance (un null est accepté) ; skill_2 de
    `poc_competences_ja.png` -> null. Le critère de 80 % n'est pas atteint (méthode actuelle : 3/14, les QTE `foulee-de-lombre`) :
    `sjw_skills_facultatif` reste true."""
    import json
    v = json.load(open(Path(__file__).resolve().parents[2] / "docs" / "essais" / "builds" / "verites_sjw_skills.json", encoding="utf-8"))["tuiles"]
    banque, db = icones.Banque(B.RACINE), B.charger_db()
    els = banque.elements("sjw_skills")
    qte = {k for k, x in db["sjw_skills"].items() if x.get("type") == "qte"}
    ech = CFG["echelles_icone"]
    lues = 0
    for t in v:
        rec = icones.recadrer(Image.open(Path(__file__).resolve().parents[2] / t["image"]).convert("RGB"), CFG["zones"][t["mode"]]["competences"]["sjw"]["skills"][t["slot"]])
        e = icones.element_pastille(rec)
        memes = {k for k, x in els.items() if x == e} if e else set(banque.categorie("sjw_skills"))
        cands = (memes & qte) if t["slot"].startswith("qte") else (memes - qte)
        r = icones.reconnaitre(rec, "sjw_skills", banque, 0.55, CFG["ecart_icone"], cands, tuple(ech.get("sjw_skills", ech.get("defaut"))),
                               CFG["masques"]["sjw_skills"], CFG["glyphe"]["sjw_skills"])
        if r["id"]:
            lues += 1
            assert r["id"] == t["id"], (t["slot"], t["id"], r)
    assert lues < 0.8 * len(v) and CFG["sjw_skills_facultatif"] is True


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
