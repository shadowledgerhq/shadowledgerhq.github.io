"""06/12 : vote par colonne des artefacts (etape2.json > vote_colonne_artefacts) et builds automatiques du PC désigné (pc_builds_auto)."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import builds as B
import pc_builds_auto as A

P = {"actif": True, "moyenne_min": 0.5, "ecart_min": 0.06, "plancher": 0.45, "rang_max": 3}
ARM = ("helmet", "chestplate", "gloves", "boots")


def _lect(owner, scores_par_slot, ids):
    return {(owner, "artifacts", s): {"cat": "artifact_pieces", "res": [
        {"id": ids.get(s), "score": max(sc.values()), "best_id": max(sc, key=sc.get) + "--" + s,
         "scores": {k + "--" + s: v for k, v in sc.items()}}]} for s, sc in scores_par_slot.items()}


def _obs():
    return {"unmatched": [], "notes": [], "faibles": [], "conflits": []}


def test_colonne_complete_les_pieces_non_lues():
    sc = {"helmet": {"a": 0.80, "b": 0.50}, "chestplate": {"a": 0.78, "b": 0.52}, "gloves": {"a": 0.52, "b": 0.50},
          "boots": {"a": 0.48, "b": 0.46}}
    ids = {"helmet": "a--helmet", "chestplate": "a--chestplate"}
    lect = _lect("hunter_1", sc, ids)
    valeurs = {k: ids.get(k[2]) for k in lect}
    obs = _obs()
    obs["unmatched"] = [{"element": "artifacts", "owner": "hunter_1", "slot": s} for s in ("gloves", "boots")]
    B._vote_colonne_artefacts(lect, valeurs, obs, {"vote_colonne_artefacts": P})
    assert valeurs[("hunter_1", "artifacts", "gloves")] == "a--gloves" and valeurs[("hunter_1", "artifacts", "boots")] == "a--boots"
    assert obs["unmatched"] == [] and "artifacts" in obs["faibles"]
    assert "set complété par la colonne : gloves (hunter_1)" in obs["notes"]


def test_colonne_ne_change_jamais_une_piece_reconnue_ni_sans_ecart():
    sc = {s: {"a": 0.70, "b": 0.50} for s in ARM}
    sc["boots"] = {"a": 0.40, "b": 0.80}
    ids = {"helmet": "a--helmet", "chestplate": "a--chestplate", "gloves": "a--gloves", "boots": "b--boots"}
    lect = _lect("sjw", sc, ids)
    lect = {("sjw", "sjw_artifacts", k[2]): v for k, v in lect.items()}
    valeurs = {k: ids[k[2]] for k in lect}
    B._vote_colonne_artefacts(lect, valeurs, _obs(), {"vote_colonne_artefacts": P})
    assert valeurs[("sjw", "sjw_artifacts", "boots")] == "b--boots"
    # deux sets au coude à coude : rien n'est complété
    sc2 = {s: {"a": 0.60, "b": 0.58} for s in ARM}
    lect2 = _lect("hunter_2", sc2, {})
    val2 = {k: None for k in lect2}
    B._vote_colonne_artefacts(lect2, val2, _obs(), {"vote_colonne_artefacts": P})
    assert all(v is None for v in val2.values())


def test_colonne_plancher_et_desactivation():
    sc = {"helmet": {"a": 0.9, "b": 0.3}, "chestplate": {"a": 0.9, "b": 0.3}, "gloves": {"a": 0.9, "b": 0.3}, "boots": {"a": 0.30, "b": 0.35}}
    lect = _lect("hunter_3", sc, {s: "a--" + s for s in ARM[:3]})
    valeurs = {k: (None if k[2] == "boots" else "a--" + k[2]) for k in lect}
    B._vote_colonne_artefacts(lect, valeurs, _obs(), {"vote_colonne_artefacts": P})
    assert valeurs[("hunter_3", "artifacts", "boots")] is None             # score du set sous le plancher : jamais forcé
    sc["boots"] = {"a": 0.5, "b": 0.3}
    lect = _lect("hunter_3", sc, {})
    valeurs = {k: None for k in lect}
    B._vote_colonne_artefacts(lect, valeurs, _obs(), {"vote_colonne_artefacts": {**P, "actif": False}})
    assert all(v is None for v in valeurs.values())


def test_builds_auto_pc_designe_et_intervalle():
    cfg = {"actif": True, "pc": "pc-boulot", "intervalle_h": 8}
    t = datetime(2026, 12, 6, 14, tzinfo=timezone.utc)
    assert A.a_faire("pc-boulot", t, cfg, {})[0]
    assert not A.a_faire("pc-perso", t, cfg, {})[0]
    assert not A.a_faire("pc-boulot", t, cfg, {"dernier": (t - timedelta(hours=3)).isoformat()})[0]
    assert A.a_faire("pc-boulot", t, cfg, {"dernier": (t - timedelta(hours=9)).isoformat()})[0]
    assert not A.a_faire("pc-boulot", t, {**cfg, "actif": False}, {})[0]
    assert A.est_designe("PC-Boulot", cfg) and not A.est_designe(None, cfg)


def test_config_reelle():
    c = A.config()
    assert c["pc"] == "pc-boulot" and c["intervalle_h"] >= 1
    assert B.charger_config()["vote_colonne_artefacts"]["actif"] is True


def test_fin_de_daily_lance_les_builds_une_fois():
    import tempfile
    import pc
    with tempfile.TemporaryDirectory() as tmp:
        etat = Path(tmp) / "builds_auto.json"
        ancien = A.ETAT
        A.ETAT = etat
        noter_ancien = A.noter
        A.noter = lambda instant, resume, chemin=etat: noter_ancien(instant, resume, chemin)
        lire_ancien = A.lire_etat
        git_ancien = pc.Git
        A.lire_etat = lambda chemin=etat: lire_ancien(chemin)
        try:
            appels = []
            faux = lambda semaine, outils, git, journal=None, reseau=None: appels.append(semaine) or [{"status": "build_partiel"}]

            class R:
                nom, role = "pc-boulot", "renfort"
            t = datetime(2026, 12, 6, 14, tzinfo=timezone.utc)
            cfg = {"pc": {"yt_dlp": "yt-dlp"}}
            pc.Git = lambda: None
            assert pc.builds_automatiques(R, cfg, "2026-12-03", t, faux, pause=False) == [{"status": "build_partiel"}]
            assert pc.builds_automatiques(R, cfg, "2026-12-03", t + timedelta(hours=1), faux, pause=False) is None   # intervalle
            R.nom = "pc-perso"
            assert pc.builds_automatiques(R, cfg, "2026-12-03", t + timedelta(hours=20), faux, pause=False) is None   # pas désigné
            R.nom = "pc-boulot"
            casse = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("429"))
            assert pc.builds_automatiques(R, cfg, "2026-12-03", t + timedelta(hours=20), casse, pause=False) is None   # échec sans crash
            assert appels == ["2026-12-03"]
        finally:
            A.ETAT, A.noter, A.lire_etat, pc.Git = ancien, noter_ancien, lire_ancien, git_ancien


if __name__ == "__main__":
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            f()
            print("ok", nom)
