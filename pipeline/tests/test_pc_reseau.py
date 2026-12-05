"""Verrou par vidéo entre PC (pc_reseau.py) : vrai dépôt git « distant » local, deux clones = deux PC."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc_reseau


def g(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True,
                   env={**__import__("os").environ, **pc_reseau.ENV_GIT})


class Horloge:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


def monde():
    tmp = Path(tempfile.mkdtemp())
    g(tmp, "init", "--bare", "-b", "main", "origin.git")
    clones = []
    for n in ("a", "b"):
        g(tmp, "clone", "-q", "origin.git", n)
        clones.append(tmp / n)
    h = Horloge()
    perso = pc_reseau.Reseau(clones[0], "pc-perso", "principal", horloge=h)
    lycee = pc_reseau.Reseau(clones[1], "pc-lycee", "renfort", horloge=h)
    return perso, lycee, h


def test_un_seul_pc_prend_la_video():
    perso, lycee, _ = monde()
    assert perso.prendre("vid1") is True
    assert lycee.prendre("vid1") is False          # déjà pris : l'autre PC ne la lit pas
    assert lycee.prendre("vid2") is True           # une autre vidéo reste libre
    assert perso.prendre("vid1") is True           # reprise par son propriétaire (même passage relancé)


def test_course_simultanee_une_seule_gagnante():
    perso, lycee, _ = monde()
    perso.lire(), lycee.lire()                       # les deux ont vu « libre »
    sha_p = perso._commit({"pc": "pc-perso", "etat": "en_cours", "expire": 9e9})
    sha_l = lycee._commit({"pc": "pc-lycee", "etat": "en_cours", "expire": 9e9})
    ref = "refs/heads/verrou/course"
    c1 = perso._git("push", "--quiet", "origin", f"{sha_p}:{ref}")[0]
    c2 = lycee._git("push", "--quiet", "origin", f"{sha_l}:{ref}")[0]
    assert (c1 == 0) != (c2 == 0)          # exactement une gagnante


def test_verrou_perime_repris():
    perso, lycee, h = monde()
    assert perso.prendre("vid1")
    h.t += 91 * 60                                  # PC éteint : le verrou de 90 min est périmé
    assert lycee.prendre("vid1") is True
    assert perso.prendre("vid1") is False


def test_fait_garde_la_video_puis_expire():
    perso, lycee, h = monde()
    assert perso.prendre("vid1")
    assert perso.terminer("vid1")
    h.t += 3600
    assert lycee.prendre("vid1") is False          # faite il y a 1 h, données peut-être pas encore sur main
    h.t += 6 * 3600
    assert lycee.prendre("vid1") is True


def test_abandon_libere():
    perso, lycee, _ = monde()
    assert perso.prendre("vid1")
    assert perso.abandonner("vid1")
    assert lycee.prendre("vid1") is True


def test_reseau_coupe_ne_prend_rien():
    perso, _, _ = monde()
    perso.racine = Path(tempfile.mkdtemp())        # pas un dépôt git
    assert perso.prendre("vid1") is False


def test_battement_et_secours():
    perso, lycee, h = monde()
    lycee.lire()
    assert lycee.principal_silencieux()             # jamais vu : secours
    assert perso.battement()
    lycee.lire()
    assert not lycee.principal_silencieux()
    assert lycee.ordonner(["a", "b", "c"]) == ["c", "b", "a"]      # renfort : par la fin
    assert perso.ordonner(["a", "b", "c"]) == ["a", "b", "c"]
    h.t += 4 * 3600                                 # le principal se tait depuis 4 h
    lycee.lire()
    assert lycee.principal_silencieux()
    assert lycee.ordonner(["a", "b", "c"]) == ["a", "b", "c"]      # secours : ordre normal


def test_nettoyage():
    perso, _, h = monde()
    perso.prendre("vid1")
    perso.terminer("vid1")
    h.t += 100 * 3600
    perso.lire()
    assert perso.nettoyer() == 1
    perso.lire()
    assert "vid1" not in perso.verrous


def test_config_sans_nom_desactive():
    assert pc_reseau.depuis_config({}, ".") is None
    r = pc_reseau.depuis_config({"pc_nom": "PC Lycée", "pc_role": "renfort"}, ".")
    assert r.nom == "pc-lycée" and r.role == "renfort"


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("ok", nom)


def test_principal_faible_lit_seulement_en_secours():
    perso, lycee, h = monde()
    perso.lecture = "secours"
    lycee.battement()
    perso.lire()
    assert perso.renfort_actif() and not perso.peut_lire()       # un renfort vit : le perso laisse la lecture
    assert lycee.peut_lire()                                     # un renfort lit toujours
    h.t += 4 * 3600                                              # renfort muet depuis 4 h : secours
    perso.lire()
    assert not perso.renfort_actif() and perso.peut_lire()
    perso.lecture = "toujours"
    lycee.battement(); perso.lire()
    assert perso.peut_lire()                                     # sans réglage : comportement d'avant


def monde3():
    tmp = Path(tempfile.mkdtemp())
    g(tmp, "init", "--bare", "-b", "main", "origin.git")
    h = Horloge()
    pcs = {}
    for n, role, lecture in (("pc-perso", "principal", "secours"), ("pc-boulot", "renfort", "toujours"), ("pc-lycee", "renfort", "toujours")):
        g(tmp, "clone", "-q", "origin.git", n)
        pcs[n] = pc_reseau.Reseau(tmp / n, n, role, horloge=h, lecture=lecture)
    return pcs, h


def test_repartition_boulot_en_tete_lycee_en_queue():
    """05/12 : le boulot (16 Go) prend la tête de la file (candidates top 10), le lycée la fin ; le perso en secours ne pousse pas les renforts à la fin."""
    pcs, h = monde3()
    f = ["a", "b", "c"]
    pcs["pc-perso"].battement(); pcs["pc-boulot"].battement(); pcs["pc-lycee"].battement()
    for r in pcs.values():
        r.lire()
    assert pcs["pc-boulot"].ordonner(f) == ["a", "b", "c"]         # perso en secours : pas devant le boulot
    assert pcs["pc-lycee"].ordonner(f) == ["c", "b", "a"]          # boulot vivant : le lycée prend la fin
    h.t += 4 * 3600                                                # boulot éteint depuis 4 h
    pcs["pc-lycee"].battement(); pcs["pc-lycee"].lire()
    assert pcs["pc-lycee"].ordonner(f) == ["a", "b", "c"]          # secours : le lycée reprend la tête


def test_perso_actif_normal_devant_les_renforts():
    pcs, _ = monde3()
    pcs["pc-perso"].lecture = "toujours"                           # perso qui lit (réglage normal d'un PC puissant)
    pcs["pc-perso"].battement(); pcs["pc-boulot"].battement()
    pcs["pc-boulot"].lire()
    assert pcs["pc-boulot"].ordonner(["a", "b"]) == ["b", "a"]


def test_relecture_leve_le_verrou_fait():
    """05/12 : CKnyudAGR8w lue à 14h12 (verrou « fait » 6 h), relecture posée à 16h00 : les renforts ne pouvaient pas la reprendre avant 20h12."""
    perso, lycee, h = monde()
    assert lycee.prendre("vid1") and lycee.terminer("vid1")
    h.t += 3600
    assert lycee.prendre("vid1") is False          # bloquée par le verrou « fait »
    assert perso.liberer_fait("vid1") is True      # le principal pose la relecture : verrou levé
    assert lycee.prendre("vid1") is True           # relue tout de suite
    assert perso.liberer_fait("vid1") is False     # verrou « en_cours » (lecture en cours ailleurs) : laissé
    assert perso.prendre("vid1") is False
    assert perso.liberer_fait("absente") is False
