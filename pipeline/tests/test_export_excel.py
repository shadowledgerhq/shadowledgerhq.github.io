"""Export Excel (SPEC §5.6, v21) : formats BOT/POC/GB, détail des runs, dégâts, séparation « À vérifier », Top 10, page de garde, Rejetées."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_excel as ex


def run(mode, joueur, total, unite, confiance="sur", rang=None, **kw):
    r = {"mode": mode, "player": joueur, "score": {"total": total, "runs": kw.pop("runs", [total]), "unit": unite}, "confidence": confiance,
         "rank": rang, "video_id": "v_" + joueur, "video_ids": kw.pop("video_ids", ["v_" + joueur]), "published_at": "2026-11-13T11:14:16+01:00",
         "notes": kw.pop("notes", "")}
    r.update(kw)
    return r


def test_formats():
    assert ex.temps(19.926) == "00:19.926" and ex.temps(19.0) == "00:19.000" and ex.temps(125.5) == "02:05.500"
    assert ex.entier(131449789393717) == "131 449 789 393 717" and ex.arrondi(7.9e12) == "7,90 T"
    assert ex.notes_propres("a; boss non contrôlé; b") == "a; b"
    poc = run("poc", "P", 3, "damage", runs=[2, 1], runs_detail=[{"team": 1}, {"team": 2}])
    assert ex.detail_runs(poc) == "Équipe 1 : 2 · Équipe 2 : 1"
    gb = run("gb", "G", 156, "rage_count", runs_detail=[{"team": None, "damage": 7907273299084, "damage_exact": True}])
    assert ex.detail_runs(gb) == "? : 156" and ex.degats_gb(gb) == (7907273299084, True)
    gb2 = run("gb", "H", 332, "rage_count", runs=[167, 165], runs_detail=[{"team": 1, "damage": 17.28e12, "damage_exact": False}, {"team": 2, "damage": 15.55e12, "damage_exact": True}])
    el = {"mode": "gb", "score": {"runs": [156, 137], "unit": "rage_count"},
          "runs_detail": [{"team": None, "element": "fire", "element_source": "titre"}, {"team": 2, "element": "light", "element_source": "titre+ecran"}]}
    assert ex.detail_runs(el) == "Feu (titre) : 156 · Lumière : 137"                       # v30 : élément en français, « (titre) » si titre seul
    assert ex.detail_runs(gb2) == "Groupe 1 : 167 · Groupe 2 : 165" and ex.degats_gb(gb2)[1] is False
    assert ex.detail_runs(run("bot", "B", 19.9, "seconds")) == ""
    assert ex.joueur(run("bot", "B", 19.9, "seconds", player_ingame="Pseudo")) == "B (Pseudo)" and ex.joueur(run("poc", "B", 1, "damage", player_ingame="x")) == "B"


def test_colonnes_gb_runs_et_totaux():
    r = run("gb", "H", 332, "rage_count", runs=[167, 165], runs_detail=[
        {"team": 1, "element": "fire", "damage": 17280000000001, "damage_exact": True},
        {"team": 2, "element": "dark", "element_source": "titre", "damage": 15.55e12, "damage_exact": False}])
    d = ex.ligne(r, "gb", 1)
    assert d["Feu"] == "Feu" and d["Feu RC"] == 167 and d["Feu dégâts"] == 17280000000001
    assert d["Ténèbres"] == "Ténèbres (titre)" and d["Ténèbres RC"] == 165 and d["Ténèbres dégâts"] == "≈ 15,55 T (arrondi)"
    assert d["Total RC"] == 332 and d["Total dégâts"] == "≈ 32,83 T (arrondi)"
    ex2 = run("gb", "G", 100, "rage_count", runs=[100], runs_detail=[{"damage": 5000000000001, "damage_exact": True}])
    d2 = ex.ligne(ex2, "gb", 1)
    assert d2["Total dégâts"] == 5000000000001 and d2["Feu RC"] is None and d2["Autre run RC"] == 100


def test_ordre_et_lignes():
    bot = [run("bot", n, t, "seconds", "a_verifier") for n, t in (("A", 29.0), ("B", 19.9), ("C", 23.2))]
    assert [l["Joueur"] for l in ex.lignes_mode(bot, "bot")] == ["B", "C", "A"]
    gb = [run("gb", n, t, "rage_count", "a_verifier") for n, t in (("A", 165), ("B", 189))]
    mixte = bot + [run("bot", "Z", 99.0, "seconds", rang=1)]
    assert [l["Joueur"] for l in ex.lignes_mode(mixte, "bot")] == ["B", "C", "A", "Z"] and [l["Joueur"] for l in ex.lignes_mode(gb, "gb")] == ["B", "A"]
    deux = [run("gb", "A", 10, "rage_count", "a_verifier", video_ids=["x", "y"])]
    assert ex.colonnes_mode("gb", 2) == ["Rang", "Joueur", "Ténèbres", "Ténèbres RC", "Ténèbres dégâts", "Feu", "Feu RC", "Feu dégâts", "Total RC", "Total dégâts", "Statut", "Détail dégâts", "Publiée (Paris)", "Vidéo", "Vidéo 2", "Notes"]
    assert ex.lignes_mode(deux, "gb")[0]["Vidéo 2"].endswith("/watch?v=y") and ex.lignes_mode(deux, "gb", gele=True)[0]["Statut"] == "Non vérifié"


def test_fichier():
    try:
        import openpyxl
    except ImportError:
        return
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "data" / "runs" / "2026-11-12"
        d.mkdir(parents=True)
        poc = [run("poc", f"J{i}", (20 - i) * 10**12, "damage", rang=i + 1, runs=[(20 - i) * 10**12]) for i in range(12)] + [run("poc", "Prov", 5 * 10**12, "damage", "a_verifier")]
        (d / "poc.json").write_text(json.dumps(poc), encoding="utf-8")
        (d / "bot.json").write_text(json.dumps([run("bot", "B", 19.926, "seconds", "a_verifier", player_ingame="Pseudo", notes="x; boss non contrôlé")]), encoding="utf-8")
        (d / "hotm-gate-inconnue.json").write_text(json.dumps([run("hotm", "H", 5, "points")]), encoding="utf-8")
        (d / "_meta.json").write_text(json.dumps({"week": "2026-11-12", "frozen": False}), encoding="utf-8")
        r = Path(tmp) / "data" / "rejected"
        r.mkdir()
        (r / "2026-11-12.json").write_text(json.dumps([{"video_id": "abc", "channel_id": "UC1", "title": "Titre", "reason": "live", "detail": "d"}]), encoding="utf-8")
        wb = openpyxl.load_workbook(ex.exporter("2026-11-12", racine=tmp))
        assert wb.sheetnames == ["Shadow Ledger", "POC", "BOT", "GB", "Rejetées"]
        poc_ws = wb["POC"]
        assert poc_ws["D6"].value == 20 * 10**12 and poc_ws["D6"].number_format == "#,##0" and poc_ws["E6"].value == "?" and poc_ws["F6"].value == "20 000 000 000 000"      # entier complet
        valeurs = [poc_ws.cell(k, 2).value for k in range(6, 22)]
        assert not any(str(v).startswith("À vérifier") for v in valeurs)                        # 06/12 : tableau unique, pas de séparateur
        assert "Prov" in [str(c.value) for row in poc_ws.iter_rows(min_row=6) for c in row if c.value]
        assert poc_ws["B6"].fill.fgColor.rgb.endswith(ex.TOP10) and not poc_ws["B16"].fill.fgColor.rgb.endswith(ex.TOP10)   # Top 10 marqué (10 lignes)
        bot_ws = wb["BOT"]
        assert bot_ws["C6"].value == "B (Pseudo)" and bot_ws["D6"].number_format == "mm:ss.000" and "boss non contrôlé" not in bot_ws["H6"].value
        assert "HOTM" not in wb.sheetnames and wb["Rejetées"]["B6"].value == "Titre" and wb["Rejetées"]["B6"].hyperlink.target.endswith("abc")
        garde = [str(c.value) for row in wb["Shadow Ledger"].iter_rows() for c in row if c.value]
        assert any("ESSAI — non publié" in t for t in garde) and any("Provisoire" in t for t in garde) and any(ex.CREDIT == t for t in garde)
        assert any(t.startswith("BOT : ") for t in garde)


def test_gb_couple_tenebres_lumiere_et_inconnu():
    """22/12 : une colonne par élément du couple de la semaine ; run d'élément inconnu visible dans `Autre run`, jamais dans une colonne d'élément."""
    c = ("dark", "light")
    lum = {"mode": "gb", "score": {"total": 200, "unit": "rage_count", "runs": [200]}, "runs_detail": [{"element": "light", "damage": 9}]}
    d = ex.ligne(lum, "gb", 1, couple=c)
    assert d["Ténèbres"] is None and d["Ténèbres RC"] is None and (d["Lumière"], d["Lumière RC"]) == ("Lumière", 200) and d["Autre run"] is None
    deux = {"mode": "gb", "score": {"total": 410, "unit": "rage_count", "runs": [210, 200]}, "runs_detail": [{"element": "light"}, {"element": "dark"}]}
    d = ex.ligne(deux, "gb", 1, couple=c)
    assert (d["Ténèbres RC"], d["Lumière RC"]) == (200, 210)
    inc = {"mode": "gb", "score": {"total": 300, "unit": "rage_count", "runs": [150, 150]}, "runs_detail": [{"element": None}, {"element": "dark"}]}
    d = ex.ligne(inc, "gb", 1, couple=c)
    assert d["Ténèbres RC"] == 150 and d["Autre run"] == "?" and d["Autre run RC"] == 150 and d["Lumière"] is None
    assert ex.colonnes_mode("gb", 1, couple=c, autres=1)[2:10] == ["Ténèbres", "Ténèbres RC", "Ténèbres dégâts", "Lumière", "Lumière RC", "Lumière dégâts", "Autre run", "Autre run RC"]
    assert ex.couple_semaine("2026-12-10", [], ".") == ("fire", "wind") and ex.couple_semaine("2099-01-01", [lum], ".") == ("dark", "light")


if __name__ == "__main__":
    test_formats()
    test_ordre_et_lignes()
    test_fichier()
    test_gb_couple_tenebres_lumiere_et_inconnu()
    print("ok")


def test_degats_lus_a_l_ecran_affiches_en_entier():
    """05/12 : un Final Score lu en entier mais non recoupé s'affiche complet (`lu`), jamais arrondi ; un titre/HUD reste `≈ … (arrondi)`."""
    r = run("gb", "W", 205, "rage_count", "sur")
    r["runs_detail"] = [{"damage": 97203285808788, "damage_exact": False, "damage_lu": True, "damage_images": 1}]
    l = ex.ligne(r, "gb", 1)
    assert l["Autre run dégâts"] == "97 203 285 808 788 (lu, 1 image, non recoupé)" and l["Total dégâts"].startswith("97 203 285 808 788")
    r["runs_detail"] = [{"damage": 96300000000000, "damage_exact": False, "damage_lu": False}]
    assert ex.ligne(r, "gb", 1)["Autre run dégâts"].startswith("≈ 96,30 T")
    r["runs_detail"] = [{"damage": None}]
    assert ex.ligne(r, "gb", 1)["Autre run dégâts"] == "—"


def test_gb_nombres_reels_et_detail():
    """Affichage v57 : dégâts GB = nombres réels (format #,##0), fiabilité séparée dans « Détail dégâts »."""
    r = run("gb", "W", 407, "rage_count", "sur", runs=[205, 202])
    r["runs_detail"] = [{"damage": 97203285808788, "damage_exact": False, "damage_lu": True, "damage_images": 1},
                        {"damage": 15.5e12, "damage_exact": False, "damage_lu": False}]
    l = ex.ligne(r, "gb", 1)
    assert l["_num"]["Autre run dégâts"] == (97203285808788, False) and l["_num"]["Autre run 2 dégâts"] == (15500000000000, True)
    assert l["Détail dégâts"] == "Autre run lu (1) · Autre run 2 ≈ arrondi"
    assert l["_num"]["Total dégâts"][1] is True


def test_poc_une_colonne_par_run():
    r = {"mode": "poc", "score": {"total": 389, "unit": "points", "runs": [198, 191]},
         "runs_detail": [{"element": "dark"}, {"element": "fire"}]}
    d = ex.ligne(r, "poc", 1)
    assert (d["Run 1"], d["Run 1 score"], d["Run 2"], d["Run 2 score"]) == ("Ténèbres", "198", "Feu", "191")
    assert ex.colonnes_mode("poc", 1)[:7] == ["Rang", "Joueur", "Score", "Run 1", "Run 1 score", "Run 2", "Run 2 score"]


def test_gb_colonne_par_element_fixe():
    r = {"mode": "gb", "score": {"total": 389, "unit": "rage_count", "runs": [191, 198]},
         "runs_detail": [{"element": "fire", "damage": 5}, {"element": "dark", "damage": 7}]}
    d = ex.ligne(r, "gb", 1)
    assert (d["Ténèbres"], d["Ténèbres RC"], d["Feu"], d["Feu RC"]) == ("Ténèbres", 198, "Feu", 191)
    assert d["_num"]["Ténèbres dégâts"][0] == 7 and d["_num"]["Feu dégâts"][0] == 5
    r2 = {"mode": "gb", "score": {"total": 100, "unit": "rage_count", "runs": [100]}, "runs_detail": [{"element": "fire"}]}
    d2 = ex.ligne(r2, "gb", 1)
    assert d2["Ténèbres"] is None and d2["Feu"] == "Feu" and d2["Feu RC"] == 100


def test_titres_onglets_valides(tmp_path):
    """02/01 : « BOI ? » faisait planter openpyxl (caractère interdit dans un titre d'onglet)."""
    for cle in list(ex.NOMS) + ["hotm gate 3", "a/b?c*[d]:e" * 5]:
        t = ex._titre_feuille(cle)
        assert t and len(t) <= 31 and not set(t) & set("\\/*?:[]"), cle
    dossier = tmp_path / "data" / "runs" / "2026-12-31"
    dossier.mkdir(parents=True)
    (dossier / "boi-inconnu.json").write_text(json.dumps([run("boi", "H", None, "rounds", "a_verifier", runs=[])]), encoding="utf-8")
    assert ex.exporter("2026-12-31", sortie=tmp_path / "out", racine=tmp_path).exists()
