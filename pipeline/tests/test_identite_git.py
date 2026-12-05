"""Identité git locale posée si absente (PC lycée : « Please tell me who you are »), jamais écrasée."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc


def _dep(t):
    subprocess.run(["git", "init", "-q", str(t)], check=True)


def _cfg(t, k):
    return subprocess.run(["git", "config", "--local", k], cwd=t, capture_output=True, text=True).stdout.strip()


def test_pose_si_absente_et_ne_remplace_pas():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        _dep(d)
        loc = d / "pc_local.json"
        loc.write_text(json.dumps({"pc_nom": "pc-lycee"}), encoding="utf-8")
        ancien, pc.CONFIG_PC_LOCALE = pc.CONFIG_PC_LOCALE, loc
        env = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "HOME")}
        os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, HOME=str(d))
        try:
            posees = pc.Git(d).assurer_identite()
            assert posees == {"user.name": "pc-lycee", "user.email": "pc-lycee@users.noreply.github.com"}
            assert _cfg(d, "user.email") == "pc-lycee@users.noreply.github.com"
            # un commit passe maintenant par Git._run
            (d / "a").write_text("x")
            g = pc.Git(d)
            g._run("add", "a"); g._run("commit", "-m", "t")
            # identité existante : intacte
            subprocess.run(["git", "config", "user.email", "x@y"], cwd=d, check=True)
            assert pc.Git(d).assurer_identite() == {}
            assert _cfg(d, "user.email") == "x@y"
        finally:
            pc.CONFIG_PC_LOCALE = ancien
            for k, v in env.items():
                if v is None: os.environ.pop(k, None)
                else: os.environ[k] = v


if __name__ == "__main__":
    test_pose_si_absente_et_ne_remplace_pas(); print("OK")
