"""08/12 (pc boulot) : un octet 0x8f dans la sortie d'un outil ne doit jamais faire planter le passage (cp1252 strict)."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sous_processus

CODE = "import sys; sys.stdout.buffer.write(b'ok \\x8f \\x81 fin'); sys.stdout.buffer.flush()"


def test_octet_0x8f_sans_encoding():
    sous_processus.installer()
    r = subprocess.run([sys.executable, "-c", CODE], capture_output=True, text=True)       # aucun encoding : cas du crash
    assert r.stdout.startswith("ok ") and r.stdout.endswith(" fin")


def test_popen_universal_newlines_et_helper():
    sous_processus.installer()
    p = subprocess.Popen([sys.executable, "-c", CODE], stdout=subprocess.PIPE, universal_newlines=True)
    assert "fin" in p.communicate()[0]
    assert "fin" in sous_processus.executer([sys.executable, "-c", CODE]).stdout


def test_encoding_explicite_respecte():
    sous_processus.installer()
    r = subprocess.run([sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'\\xe9')"], capture_output=True, encoding="latin-1")
    assert r.stdout == "é"


def test_mode_binaire_inchange():
    sous_processus.installer()
    assert subprocess.run([sys.executable, "-c", CODE], capture_output=True).stdout.startswith(b"ok ")


if __name__ == "__main__":
    test_octet_0x8f_sans_encoding(); test_popen_universal_newlines_et_helper(); test_encoding_explicite_respecte(); test_mode_binaire_inchange()
    print("ok")
