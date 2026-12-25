"""25/12 : le crash « disque plein » du pc lycée, écrit dans `_rapport_pc.md`, était compté au pc perso."""
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]


def test_bloc_attribue_a_son_auteur_et_resynchro_non_comptee(tmp_path):
    (tmp_path / "pipeline").mkdir()
    for f in ("activite_pc.py", "semaine.py", "sous_processus.py"):
        (tmp_path / "pipeline" / f).write_bytes((SOURCE / f).read_bytes())

    def git(*a, date="2026-12-24T20:00:00+00:00"):
        env = {"GIT_COMMITTER_DATE": date, "GIT_AUTHOR_DATE": date, "PATH": __import__("os").environ["PATH"], "HOME": str(tmp_path)}
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True, env=env)

    git("init", "-q")
    rapport = tmp_path / "data" / "runs" / "2026-12-24" / "_rapport_pc.md"
    rapport.parent.mkdir(parents=True)
    rapport.write_text("<!-- passage-pc pc-daily 2026-12-24T20:00:00+00:00 -->\n- Vidéos traitées ce passage : 0\n"
                       "- Erreurs bloquantes : crash : DisquePlein\n", encoding="utf-8")
    git("add", "-A")
    git("-c", "user.name=pc-lycee", "-c", "user.email=a@b", "commit", "-qm", "données: passage PC daily interrompu")
    for i in range(2):      # la même lecture recommitée après un conflit ne gonfle pas le compte
        (tmp_path / "data" / "runs" / "2026-12-24" / "_lectures.json").write_text(f"[{i}]", encoding="utf-8")
        git("add", "-A", date="2026-12-24T20:05:00+00:00")
        git("-c", "user.name=pc-lycee", "-c", "user.email=a@b", "commit", "-qm", "données: pc-lycee lecture vidéo 2026-12-24",
            date="2026-12-24T20:05:00+00:00")
    r = subprocess.run([sys.executable, str(tmp_path / "pipeline" / "activite_pc.py"), "--maintenant", "2026-12-25T07:00:00Z"],
                       capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "| pc-perso | 0 | 0 | 0 | 0 |" in r
    assert "| pc-lycee | 1 | 0 | 0 | 1 |" in r
