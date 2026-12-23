import pc_preuve_fin


class Outils:
    cfg = {"images": {"ffmpeg": "ffmpeg"}}

    def _lancer(self, cmd, delai):
        self.cmd = cmd
        open(cmd[-1], "wb").write(b"x")


def test_toute_la_video(tmp_path):
    o = Outils()
    f = pc_preuve_fin.planche_entiere(o, "v.mp4", 289, "abc", dossier=tmp_path)
    assert f.name == "abc_entiere.jpg" and "-ss" not in o.cmd and "tile=6x6" in o.cmd[o.cmd.index("-vf") + 1]
