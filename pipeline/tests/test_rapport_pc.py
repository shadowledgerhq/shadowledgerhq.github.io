"""Rapport du PC (`_rapport_pc.md`), échecs tracés, conflit git résolu automatiquement (demande de la discussion 1, critère de gel n° 3)."""
import json
import subprocess
import sys
import tempfile
import time
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import etape1
import fusion_pc
import pc
import rapport_pc
from donnees import Donnees
from test_pc import INSTANT, SEM, VTT, FauxOutils, config_sans_images, monde


def fichier(d):
    return (d.data / "runs" / SEM / "_rapport_pc.md").read_text(encoding="utf-8")


def test_un_bloc_par_passage_jamais_efface():
    config = config_sans_images()
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        meta = pc.ouvrir_semaine(d, SEM)
        meta.setdefault("passages", {})["daily"] = "2026-11-13"       # v42 : la relance exige le passage GitHub du jour
        d.ecrire(f"runs/{SEM}/_meta.json", meta)
        pc.lancer("daily", INSTANT, d, config, FauxOutils({v: VTT for v in "abcd"}), fichier_relance=Path(tmp) / "r.json")
        pc.lancer("daily", INSTANT + timedelta(hours=2), d, config, FauxOutils({}), fichier_relance=Path(tmp) / "r.json", relance=True)
        b = rapport_pc.blocs(fichier(d))
        assert len(b) == 2 and "Passage complet" in b[0] and "Passage complet" in b[1]
        premier = b[0]
        pc.lancer("daily", INSTANT, d, config, FauxOutils({}), fichier_relance=Path(tmp) / "r.json")     # même passage rejoué : son bloc est remplacé
        b2 = rapport_pc.blocs(fichier(d))
        assert len(b2) == 2 and b2[1] == b[1]                                                              # l'autre bloc n'est jamais touché
        assert "pc-daily" in premier


def test_passage_github_recopie_le_dernier_bloc_sans_toucher_au_fichier_pc():
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        rapport_pc.ecrire_bloc(d, SEM, "pc-daily", INSTANT, pc.entete_etat(False, 0, 4, 4, ["anti-bot YouTube"]))
        rapport_pc.ecrire_bloc(d, SEM, "pc-daily", INSTANT + timedelta(hours=2), pc.entete_etat(True, 4, 0, 0, []))
        avant = fichier(d)
        res = {"gelee": False, "fichiers": {}, "a_verifier": [], "alertes_boss": [], "alertes_semaine_bot": []}
        etape1.ecrire_rapport(d, SEM, "daily", INSTANT + timedelta(hours=3), None, res, [])
        txt = (d.data / "runs" / SEM / "_rapport.md").read_text(encoding="utf-8")
        assert "Dernier passage du PC" in txt and "Passage complet : oui" in txt and "anti-bot" not in txt.split("## À vérifier")[0]
        assert fichier(d) == avant                                                                           # jamais modifié par GitHub
        d2 = monde(tempfile.mkdtemp())
        etape1.ecrire_rapport(d2, SEM, "daily", INSTANT, None, res, [])
        assert "Aucun passage du PC" in (d2.data / "runs" / SEM / "_rapport.md").read_text(encoding="utf-8")


def test_echec_ecrit_son_bloc_avec_la_cause():
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        pc.signaler_echec("daily", INSTANT, "git : conflit sur data/", d)
        pc.signaler_echec("daily", INSTANT + timedelta(hours=2), "passage interrompu (PC éteint)", d)
        b = rapport_pc.blocs(fichier(d))
        assert len(b) == 2 and all("Passage complet : non" in x for x in b)
        assert "git : conflit sur data/" in b[0] and "passage interrompu" in b[1]
        assert "Passage complet : non" in (d.data / "runs" / SEM / "_rapport.md").read_text(encoding="utf-8")


def test_verrou_perime_garde_le_detenteur_mort():
    with tempfile.TemporaryDirectory() as tmp:
        v = pc.Verrou(Path(tmp) / "pc.lock")
        (Path(tmp) / "pc.lock").write_text(json.dumps({"pid": 99999999, "passage": "daily", "debut": time.time() - 3600}))
        ok, _ = v.prendre("daily")
        assert ok and v.perime and v.perime["passage"] == "daily"
        v.liberer()


def test_fusion_processed_et_lectures():
    distant = {"a": {"status": "en_cours", "week": "w", "modes": ["poc"]}, "b": {"status": "en_cours", "week": "w"}}
    local = {"a": {"status": "termine", "week": "w", "pc": {"tri3": "fait", "tri4": "fait"}, "pc_needed": True}, "z": {"status": "en_cours"}}
    f = fusion_pc.fusionner_processed(distant, local)
    assert f["a"]["pc"]["tri4"] == "fait" and f["a"]["status"] == "termine" and f["a"]["modes"] == ["poc"]
    assert f["b"] == distant["b"] and "z" in f
    assert fusion_pc.est_propre_pc("data/runs/2026-11-12/_rapport_pc.md") and not fusion_pc.est_propre_pc("data/runs/2026-11-12/_rapport.md")


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def test_conflit_git_resolu_automatiquement():
    """Le PC et GitHub modifient les mêmes fichiers : distant pour GitHub, PC pour les tris 3-4, `_rapport_pc.md` jamais perdu."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _git(t, "init", "-q", "--bare", "-b", "main", "r.git")
        for nom in ("pcw", "gh"):
            _git(t, "clone", "-q", "r.git", nom)
            for k, v in (("user.email", "a@b"), ("user.name", "t")):
                _git(t / nom, "config", k, v)
        pcw, gh = t / "pcw", t / "gh"
        d0 = Donnees(gh)
        d0.ecrire("processed.json", {"a": {"status": "en_cours", "week": SEM}})
        d0.ecrire(f"runs/{SEM}/poc.json", {"classement": "base"})
        d0.ecrire(f"runs/{SEM}/_rapport.md", "# base\n")
        _git(gh, "checkout", "-q", "-b", "main")
        _git(gh, "add", "."); _git(gh, "commit", "-qm", "init"); _git(gh, "push", "-q", "origin", "main")
        _git(pcw, "pull", "-q", "origin", "main")
        # GitHub : classement + rapport + processed (vidéo b nouvelle)
        d0.ecrire(f"runs/{SEM}/poc.json", {"classement": "github"})
        d0.ecrire(f"runs/{SEM}/_rapport.md", "# github\n")
        d0.ecrire("processed.json", {"a": {"status": "en_cours", "week": SEM}, "b": {"status": "en_cours", "week": SEM}})
        _git(gh, "add", "."); _git(gh, "commit", "-qm", "gh"); _git(gh, "push", "-q", "origin", "main")
        # PC : mêmes fichiers modifiés + tris 3-4 + son rapport (non commités : `tirer` les commite)
        dp = Donnees(pcw)
        dp.ecrire(f"runs/{SEM}/poc.json", {"classement": "pc"})
        dp.ecrire(f"runs/{SEM}/_rapport.md", "# pc\n")
        dp.ecrire("processed.json", {"a": {"status": "termine", "week": SEM, "pc": {"tri4": "fait"}}})
        rapport_pc.ecrire_bloc(dp, SEM, "pc-daily", INSTANT, pc.entete_etat(False, 0, 1, 1, ["git : x"]))
        g = pc.Git(pcw)
        g.tirer()
        assert g.conflit_resolu is True
        assert json.loads((pcw / f"data/runs/{SEM}/poc.json").read_text())["classement"] == "github"        # distant : fichier GitHub
        assert (pcw / f"data/runs/{SEM}/_rapport.md").read_text() == "# github\n"
        p = json.loads((pcw / "data/processed.json").read_text())
        assert p["a"]["pc"]["tri4"] == "fait" and p["a"]["status"] == "termine" and "b" in p                 # fusion par vidéo
        assert len(rapport_pc.blocs((pcw / f"data/runs/{SEM}/_rapport_pc.md").read_text())) == 1             # bloc du PC conservé
        assert _git(pcw, "status", "--porcelain") == ""
        g.pousser("test")
        _git(gh, "pull", "-q", "origin", "main")
        assert (gh / f"data/runs/{SEM}/_rapport_pc.md").exists()


def test_relance_mot_nu_de_la_tache_planifiee():
    """La tâche lance `pc.py daily relance` : le mot nu devient `--relance` (erreur argparse du 15/11 à 02:32)."""
    assert pc.normaliser_argv(["daily", "relance"]) == ["daily", "--relance"]
    assert pc.normaliser_argv(["weekly", "--video", "x"]) == ["weekly", "--video", "x"]


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("OK")


def test_v28_pull_reessaye_quand_le_reseau_coupe():
    """Réseau coupé (« Could not resolve host ») : 3 nouvelles tentatives espacées, puis succès ou abandon ; pas de conflit simulé."""
    class Faux(pc.Git):
        def __init__(self, echecs):
            super().__init__(".", dormir=lambda s: pauses.append(s))
            self.echecs, self.appels = echecs, []

        def _run(self, *args):
            self.appels.append(args[0])
            if args[0] == "pull" and self.echecs > 0:
                self.echecs -= 1
                raise pc.GitErreur("git pull : fatal: unable to access 'https://github.com/x.git/': Could not resolve host: github.com")
            return ""
    pauses = []
    g = Faux(2)
    g._rebase()
    assert pauses == [30, 90] and g.appels.count("pull") == 3 and not getattr(g, "conflit_resolu", False)
    pauses.clear()
    g = Faux(9)
    try:
        g._rebase()
        assert False
    except pc.GitErreur as e:
        assert "resolve host" in str(e)
    assert pauses == [30, 90, 180] and g.appels.count("pull") == 4


def test_v31_export_non_suivi_du_pc_ne_bloque_plus_le_pull():
    """Passage du 17/11 : `exports/…/classements.xlsx` non suivi sur le PC, poussé entre-temps dans `origin/main` -> git refusait de
    l'écraser. Le fichier régénérable est retiré avant la fusion ; les autres fichiers non suivis ne sont jamais touchés."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _git(t, "init", "-q", "--bare", "-b", "main", "r.git")
        for nom in ("pcw", "gh"):
            _git(t, "clone", "-q", "r.git", nom)
            for k, v in (("user.email", "a@b"), ("user.name", "t")):
                _git(t / nom, "config", k, v)
        pcw, gh = t / "pcw", t / "gh"
        Donnees(gh).ecrire("processed.json", {})
        _git(gh, "checkout", "-q", "-b", "main")
        _git(gh, "add", "."); _git(gh, "commit", "-qm", "init"); _git(gh, "push", "-q", "origin", "main")
        _git(pcw, "pull", "-q", "origin", "main")
        (gh / "exports/2026-11-12").mkdir(parents=True)
        (gh / "exports/2026-11-12/classements.xlsx").write_text("distant")
        _git(gh, "add", "."); _git(gh, "commit", "-qm", "export"); _git(gh, "push", "-q", "origin", "main")
        (pcw / "exports/2026-11-12").mkdir(parents=True)
        (pcw / "exports/2026-11-12/classements.xlsx").write_text("local")
        (pcw / "exports/2026-11-12/autre.xlsx").write_text("garde")                      # non suivi et absent du distant : jamais touché
        Donnees(pcw).ecrire(f"runs/{SEM}/_rapport_pc.md", "bloc\n")                      # travail du PC non commité
        g = pc.Git(pcw)
        g.tirer()
        assert (pcw / "exports/2026-11-12/classements.xlsx").read_text() == "distant"
        assert (pcw / "exports/_local/2026-11-12/classements.xlsx").read_text() == "local"          # v33 : déplacé, pas supprimé
        assert g.exports_deplaces == ("exports/2026-11-12/classements.xlsx",)
        assert "exports/_local/" in pc.lignes_exports_deplaces(g)[0] and "1 fichier" in pc.lignes_exports_deplaces(g)[0]
        assert pc.lignes_exports_deplaces(pc.Git(pcw)) == []
        assert not [f for f in _git(pcw, "status", "--porcelain").splitlines() if "_local" in f]      # ignoré par git
        assert (pcw / "exports/2026-11-12/autre.xlsx").read_text() == "garde"
        assert (pcw / f"data/runs/{SEM}/_rapport_pc.md").read_text() == "bloc\n"
        assert g._liberer_exports() == []


def test_v31_relecture_demandee_cote_github_n_est_pas_ecrasee_par_le_pc():
    """17/11 : nh2D7xZ7dOQ remis `en_cours` / `tri4: a_faire` côté GitHub, mais la fusion rendait le `termine` / `inutile` du PC."""
    import fusion_pc
    distant = {"v": {"status": "en_cours", "pc_needed": True, "relecture": "2026-11-17", "pc": {"tri4": "a_faire", "results_lus": []}},
               "w": {"status": "en_cours"}}
    local = {"v": {"status": "termine", "pc_needed": False, "pc": {"tri4": "inutile"}}, "w": {"status": "termine", "pc": {"tri4": "fait"}}}
    res = fusion_pc.fusionner_processed(distant, local)
    assert res["v"]["status"] == "en_cours" and res["v"]["pc"]["tri4"] == "a_faire"            # relecture : le distant l'emporte
    assert res["w"]["status"] == "termine" and res["w"]["pc"]["tri4"] == "fait"                # comportement habituel inchangé
    # le PC a recopié le jeton : son avancement compte de nouveau
    local["v"] = {"status": "termine", "relecture": "2026-11-17", "pc": {"tri4": "fait"}}
    assert fusion_pc.fusionner_processed(distant, local)["v"]["status"] == "termine"


def test_v57_export_suivi_modifie_par_le_pc_ne_bloque_plus_le_passage():
    """07/12, pc-boulot : les builds auto régénèrent `exports/…/builds/*.pptx` (suivis, modifiés localement) -> `pull --rebase`
    refusait (« unstaged changes »), la « résolution de conflit » fusionnait puis lançait `git commit` sans rien d'indexé
    (« no changes added to commit ») : chaque passage s'arrêtait. Le fichier suivi modifié est copié dans `exports/_local/` puis
    remis à la version du dépôt ; les fichiers non suivis absents du distant (p05-…) ne sont pas touchés."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _git(t, "init", "-q", "--bare", "-b", "main", "r.git")
        for nom in ("pcw", "gh"):
            _git(t, "clone", "-q", "r.git", nom)
            for k, v in (("user.email", "a@b"), ("user.name", "t")):
                _git(t / nom, "config", k, v)
        pcw, gh = t / "pcw", t / "gh"
        Donnees(gh).ecrire("processed.json", {})
        (gh / "exports/2026-12-03/builds/gb").mkdir(parents=True)
        (gh / "exports/2026-12-03/builds/gb/p03-UupIGpEoHG4-fr.pptx").write_text("distant")
        _git(gh, "checkout", "-q", "-b", "main")
        _git(gh, "add", "."); _git(gh, "commit", "-qm", "init"); _git(gh, "push", "-q", "origin", "main")
        _git(pcw, "pull", "-q", "origin", "main")
        Donnees(gh).ecrire(f"runs/{SEM}/classement.json", {"x": 1})
        _git(gh, "add", "."); _git(gh, "commit", "-qm", "gh"); _git(gh, "push", "-q", "origin", "main")
        (pcw / "exports/2026-12-03/builds/gb/p03-UupIGpEoHG4-fr.pptx").write_text("local")       # suivi, modifié par le PC
        (pcw / "exports/2026-12-03/builds/gb/p05-JFo8vlAR5ac-fr.pptx").write_text("nouveau")     # non suivi, absent du distant
        Donnees(pcw).ecrire(f"runs/{SEM}/_rapport_pc.md", "bloc\n")
        g = pc.Git(pcw)
        g.tirer()
        assert (pcw / f"data/runs/{SEM}/classement.json").exists()                                  # pull fait
        assert (pcw / "exports/2026-12-03/builds/gb/p03-UupIGpEoHG4-fr.pptx").read_text() == "distant"
        assert (pcw / "exports/_local/2026-12-03/builds/gb/p03-UupIGpEoHG4-fr.pptx").read_text() == "local"
        assert (pcw / "exports/2026-12-03/builds/gb/p05-JFo8vlAR5ac-fr.pptx").read_text() == "nouveau"
        assert "exports/2026-12-03/builds/gb/p03-UupIGpEoHG4-fr.pptx" in g.exports_deplaces
        Donnees(pcw).ecrire(f"runs/{SEM}/_rapport_pc.md", "bloc 2\n")
        (pcw / "exports/2026-12-03/builds/gb/p03-UupIGpEoHG4-fr.pptx").write_text("local 2")    # régénéré pendant le passage
        assert g.pousser("données: essai") is True
        assert _git(t / "r.git", "log", "-1", "--format=%s", "main").strip() == "données: essai"


def test_v57_resolution_de_conflit_sans_rien_a_commiter_ne_plante_pas():
    """Arbre sale hors de data/ (fichier non suivi) après la fusion : pas de `git commit` à vide."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _git(t, "init", "-q", "--bare", "-b", "main", "r.git")
        _git(t, "clone", "-q", "r.git", "pcw")
        pcw = t / "pcw"
        for k, v in (("user.email", "a@b"), ("user.name", "t")):
            _git(pcw, "config", k, v)
        Donnees(pcw).ecrire("processed.json", {})
        _git(pcw, "checkout", "-q", "-b", "main")
        _git(pcw, "add", "."); _git(pcw, "commit", "-qm", "init"); _git(pcw, "push", "-q", "origin", "main")
        (pcw / "notes.txt").write_text("sale")
        g = pc.Git(pcw)
        g._resoudre_conflit(pc.GitErreur("essai"))
        assert g.conflit_resolu
