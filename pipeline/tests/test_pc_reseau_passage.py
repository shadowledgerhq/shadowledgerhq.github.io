"""Passage PC avec réseau de PC : le principal verrouille chaque vidéo, le renfort ne lit rien d'autre et n'écrit pas de rapport commun."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc
from test_pc import INSTANT, SEM, FauxOutils, config_sans_images, monde


class FauxReseau:
    """Même interface que pc_reseau.Reseau, sans git : `prises_par_autre` = vidéos déjà verrouillées ailleurs."""
    def __init__(self, role="principal", autres=()):
        self.nom, self.role, self.autres = "pc-test", role, set(autres)
        self.prises, self.faites, self.abandonnees, self.battements = set(), [], [], 0

    def battement(self):
        self.battements += 1
        return True

    def lire(self):
        return True

    def nettoyer(self):
        return 0

    def resume(self):
        return "réseau factice"

    peut = True

    def peut_lire(self):
        return self.peut

    def ordonner(self, videos):
        return list(videos)[::-1] if self.role == "renfort" else list(videos)

    def prendre(self, vid):
        if vid in self.autres:
            return False
        self.prises.add(vid)
        return True

    def terminer(self, vid):
        self.prises.discard(vid)
        self.faites.append(vid)
        return True

    def abandonner(self, vid):
        self.prises.discard(vid)
        self.abandonnees.append(vid)
        return True


def avec_images(monkeypatch=None):
    config = config_sans_images()
    config["pc"]["images"]["actif"] = True
    config["pc"]["sous_titres_actifs"] = False
    return config


def faux_images(lues):
    def traiter_miniature(vid, meta, outils, config, lectures, etat, journal=None, telecharger=None):
        return lectures

    def traiter_images(vid, meta, outils, config, lectures, etat, jour, journal, ocr_debug, horloge, apres):
        lues.append(vid)
        etat.update(tri3="fait", tri4="inutile")
        return lectures, None, False
    return traiter_miniature, traiter_images


def lancer(role, autres=(), peut=True):
    lues, r = [], FauxReseau(role, autres)
    r.peut = peut
    pc.traiter_miniature, pc.traiter_images = faux_images(lues)
    with tempfile.TemporaryDirectory() as tmp:
        d = monde(tmp)
        res = pc.lancer("daily", INSTANT, d, avec_images(), FauxOutils({}), journal=lambda m: None, reseau=r)
        fichiers = {"note": (d.data / "pcs" / "pc-test.json").exists(), "rapport": (d.data / "runs" / SEM / "_rapport.md").exists(),
                    "rapport_pc": (d.data / "runs" / SEM / "_rapport_pc.md").exists()}
        return lues, r, res, d, fichiers


def test_principal_saute_les_videos_verrouillees_et_marque_les_faites():
    sauve = (pc.traiter_miniature, pc.traiter_images)
    try:
        lues, r, res, d, _ = lancer("principal", autres={"b"})
    finally:
        pc.traiter_miniature, pc.traiter_images = sauve
    assert "b" not in lues and set(lues) == set("acd") & set(lues) and len(lues) >= 1
    assert sorted(r.faites) == sorted(lues) and r.prises == set() and r.battements == 1


def test_renfort_ne_fait_ni_rapport_commun_ni_sous_titres():
    sauve = (pc.traiter_miniature, pc.traiter_images)
    try:
        lues, r, res, d, f = lancer("renfort")
    finally:
        pc.traiter_miniature, pc.traiter_images = sauve
    assert lues and lues == lues[:] and r.prises == set()
    assert f == {"note": True, "rapport": False, "rapport_pc": False}


def test_pc_faible_ne_lit_pas_quand_un_renfort_vit():
    sauve = (pc.traiter_miniature, pc.traiter_images)
    try:
        lues, r, res, d, f = lancer("principal", peut=False)
    finally:
        pc.traiter_miniature, pc.traiter_images = sauve
    assert lues == [] and any("laissée(s) aux PC de renfort" in a for a in res["alertes"])


def test_plafond_par_pc_compte_les_lectures_pas_les_videos_sautees():
    """26/12 : au plus `max_par_pc` téléchargements par passage ; une vidéo verrouillée ailleurs ne consomme pas de place."""
    sauve = (pc.traiter_miniature, pc.traiter_images)
    try:
        lues, r = [], FauxReseau("principal", autres={"a"})
        pc.traiter_miniature, pc.traiter_images = faux_images(lues)
        config = avec_images()
        config["pc"]["images"]["max_par_pc"] = {"pc-test": 1}
        with tempfile.TemporaryDirectory() as tmp:
            pc.lancer("daily", INSTANT, monde(tmp), config, FauxOutils({}), journal=lambda m: None, reseau=r)
    finally:
        pc.traiter_miniature, pc.traiter_images = sauve
    assert len(lues) == 1 and "a" not in lues


if __name__ == "__main__":
    test_principal_saute_les_videos_verrouillees_et_marque_les_faites()
    test_renfort_ne_fait_ni_rapport_commun_ni_sous_titres()
    print("ok")
