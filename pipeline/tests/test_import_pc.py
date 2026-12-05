"""05/12 : crash « cannot import name 'raison_zero' from 'pc_rapport' » du pc boulot (18h00). Tous les modules du pipeline PC
s'importent ; lancé en script, pc.py est aussi le module `pc` (un `from pc import …` tardif ne recharge pas une autre version) ;
l'auto-réparation remet le code sur origin/main sans toucher aux données."""
import importlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

PIPELINE = Path(__file__).resolve().parents[1]
RACINE = PIPELINE.parent
sys.path.insert(0, str(PIPELINE))

MODULES_PC = sorted(p.stem for p in PIPELINE.glob("*.py")
                    if p.stem.startswith("pc") or p.stem in ("fusion_pc", "ordre_pc", "rapport_pc", "etat_pc", "controle_reseau"))


@pytest.mark.parametrize("nom", MODULES_PC)
def test_modules_pc_importables(nom):
    importlib.import_module(nom)


def test_noms_importes_par_pc_existent():
    import ast
    arbre = ast.parse((PIPELINE / "pc.py").read_text(encoding="utf-8"))
    for n in arbre.body:
        if isinstance(n, ast.ImportFrom) and n.module and (PIPELINE / f"{n.module}.py").exists():
            mod = importlib.import_module(n.module)
            for alias in n.names:
                assert hasattr(mod, alias.name), f"{n.module}.{alias.name} manquant"


def test_pc_en_script_est_aussi_le_module_pc():
    code = ("import sys, importlib.util\n"
            f"sys.path.insert(0, {str(PIPELINE)!r})\n"
            f"spec = importlib.util.spec_from_file_location('__main__', {str(PIPELINE / 'pc.py')!r})\n"
            "m = importlib.util.module_from_spec(spec); sys.modules['__main__'] = m\n"
            "sys.argv = ['pc.py', '--help']\n"
            "try:\n    spec.loader.exec_module(m)\nexcept SystemExit:\n    pass\n"
            "import pc, ordre_pc\n"
            "from pc import duree_minutes\n"
            "assert pc is m and duree_minutes is m.duree_minutes\n"
            "print('OK')\n")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RACINE)
    assert r.stdout.strip().endswith("OK"), r.stderr[-2000:]


def _git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True)


def test_reparer_remet_le_code_sans_toucher_aux_donnees(tmp_path):
    import pc_reparer
    origine, pc = tmp_path / "origine.git", tmp_path / "pc"
    _git(tmp_path, "init", "--bare", "-b", "main", str(origine))
    _git(tmp_path, "clone", str(origine), str(pc))
    for k, v in (("user.name", "t"), ("user.email", "t@t")):
        _git(pc, "config", k, v)
    (pc / "pipeline").mkdir(); (pc / "data").mkdir()
    (pc / "pipeline" / "pc_rapport.py").write_text("def raison_zero(): pass\n")
    (pc / "data" / "processed.json").write_text("{}\n")
    _git(pc, "add", "."); _git(pc, "commit", "-m", "v1"); _git(pc, "push", "origin", "HEAD:main")
    (pc / "pipeline" / "pc_rapport.py").write_text("# ancienne version locale\n")         # code local mélangé
    (pc / "data" / "processed.json").write_text('{"local": 1}\n')                        # données locales non poussées
    assert pc_reparer.reparer(pc, "crash : ImportError : raison_zero")
    assert "raison_zero" in (pc / "pipeline" / "pc_rapport.py").read_text()
    assert (pc / "data" / "processed.json").read_text() == '{"local": 1}\n'
    note = pc_reparer.lire_note(pc)
    assert "origin/main" in note and "raison_zero" in note
    assert pc_reparer.lire_note(pc) is None                                                # effacée après lecture


def test_une_seule_relance_et_ligne_du_rapport():
    import pc_rapport
    import pc_reparer
    assert pc_reparer.peut_relancer({}) and not pc_reparer.peut_relancer({pc_reparer.VARIABLE_RELANCE: "1"})
    pc_rapport.REPARATION = "05/12 18:00 : code remis sur origin/main"
    try:
        assert "- Code réparé : 05/12 18:00 : code remis sur origin/main" in pc_rapport.entete_etat(False, 0, 0, 0, [])
    finally:
        pc_rapport.REPARATION = None


def test_lancer_pc_bat_repare_le_code():
    bat = (PIPELINE / "pc" / "lancer_pc.bat").read_text(encoding="utf-8")
    assert "reparer_code.bat" in bat
    rep = (PIPELINE / "pc" / "reparer_code.bat").read_text(encoding="utf-8")
    assert "git checkout origin/main -- pipeline outils-pc" in rep and "data" not in rep.split("git checkout")[1].splitlines()[0]
