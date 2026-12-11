"""11/12 : un sujet de commit `verrou/*` valide en JSON mais pas un objet (« null », nombre, liste) ne doit pas faire planter `lire()` (`None.get`)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_pc_reseau import monde  # noqa: E402


def _pousser_sujet(r, sujet, ref):
    code, arbre, _ = r._git("mktree", entree="")
    code, sha, _ = r._git("commit-tree", arbre.strip(), "-m", sujet)
    assert r._git("push", "--quiet", "origin", f"{sha.strip()}:refs/heads/{ref}")[0] == 0


def test_lire_sujets_non_objets():
    perso, lycee, _ = monde()
    perso.battement()
    for i, sujet in enumerate(("null", "42", "[1,2]", "pas du json")):
        _pousser_sujet(perso, sujet, f"verrou/pc-x{i}")
        _pousser_sujet(perso, sujet, f"verrou/vid{i}")
    assert lycee.lire() is True
    assert "pc-perso" in lycee.pcs and "x0" in lycee.pcs
    assert lycee.verrous["vid0"]["pc"] is None
