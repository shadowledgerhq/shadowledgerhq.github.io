"""Garde-fou (08/12) : sous Windows, subprocess `text=True` sans `encoding` décode en cp1252 et peut rendre stdout=None
(crash « JSON … NoneType », PC muet). Tout appel de pipeline/*.py avec text=True doit fixer encoding ET errors (sinon octet invalide = crash)."""
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def test_text_true_toujours_avec_encoding():
    fautifs = []
    for f in sorted(RACINE.glob("*.py")):
        txt = f.read_text(encoding="utf-8")
        for m in re.finditer(r"subprocess\.(?:run|check_output|Popen)\(", txt):
            # appel jusqu'à la parenthèse fermante équilibrée
            i, depth = m.end(), 1
            while i < len(txt) and depth:
                depth += (txt[i] == "(") - (txt[i] == ")")
                i += 1
            appel = txt[m.start():i]
            if re.search(r"text=True|universal_newlines=True", appel) and ("encoding=" not in appel or "errors=" not in appel):
                fautifs.append(f"{f.name}:{txt[:m.start()].count(chr(10)) + 1}")
    assert not fautifs, f"subprocess text=True sans encoding : {fautifs}"


if __name__ == "__main__":
    test_text_true_toujours_avec_encoding()
    print("ok")
