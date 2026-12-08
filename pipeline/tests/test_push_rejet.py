"""08/12 : push rejeté (non-fast-forward, main a avancé après le pull) -> nouveau pull puis push, au lieu d'abandonner."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc


class FauxGit(pc.Git):
    def __init__(self, rejets, message="! [rejected] (non-fast-forward)"):
        super().__init__(dormir=lambda s: None)
        self.rejets, self.message, self.appels, self.rebases = rejets, message, 0, 0

    def _run(self, *args):
        assert args[0] == "push"
        self.appels += 1
        if self.appels <= self.rejets:
            raise pc.GitErreur(self.message)
        return ""

    def _rebase(self):
        self.rebases += 1


def test_push_rejete_puis_accepte():
    g = FauxGit(2)
    g._pousser_main()
    assert g.appels == 3 and g.rebases == 2


def test_push_rejete_toujours_leve_erreur():
    g = FauxGit(99)
    try:
        g._pousser_main()
        assert False
    except pc.GitErreur:
        pass
    assert g.appels == g.PUSH_REJETS


def test_autre_erreur_pas_de_nouvelle_tentative():
    g = FauxGit(99, "fatal: authentication failed")
    try:
        g._pousser_main()
        assert False
    except pc.GitErreur:
        pass
    assert g.appels == 1 and g.rebases == 0


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
