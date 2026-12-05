"""Le nom d'utilisateur Windows ne doit jamais figurer dans les rapports publiés (dépôt public)."""
import re, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pipeline"))
import rapport_pc

REEL = re.compile(r"(?i)(?:[A-Z]:)?(?:\\{1,2}|/)(?:Users|home)(?:\\{1,2}|/)(?!<utilisateur>)[^\\/\s'\"<>|:]+")


def test_masque():
    assert rapport_pc.masquer_profil(r"C:\Users\jean\AppData\x") == r"C:\Users\<utilisateur>\AppData\x"
    assert rapport_pc.masquer_profil("'C:\\\\Users\\\\jean\\\\a'") == "'C:\\\\Users\\\\<utilisateur>\\\\a'"
    assert rapport_pc.masquer_profil("/home/jean/x") == "/home/<utilisateur>/x"


def test_rapports_publies_sans_profil():
    for f in (RACINE / "data" / "runs").glob("*/_rapport_pc.md"):
        m = REEL.search(f.read_text(encoding="utf-8"))
        assert not m, f"{f.name} : nom d'utilisateur visible : {m.group(0)}"


if __name__ == "__main__":
    test_masque(); test_rapports_publies_sans_profil(); print("ok")
