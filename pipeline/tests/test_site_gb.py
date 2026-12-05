"""Tableau GB du site (site/statut.js) : statut sûr / à vérifier, raisons déduites des champs, dégâts exacts ou « ≈ ». Exige Node ; sauté sinon."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")


def _js(code):
    r = subprocess.run([NODE, "-e", f"const S=require('{RACINE}/site/statut.js');const fmt=(v,e)=>String(v);{code}"], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _ligne(**kw):
    r = {"confidence": "sur", "rank": 1, "score": {"total": 347, "runs": [175, 172]},
         "runs_detail": [{"element": "fire", "damage": 10, "damage_exact": True}, {"element": "dark", "damage": 5, "damage_exact": False}]}
    r.update(kw)
    return r


def test_sur_si_json_sur_classe_et_elements_lus():
    if not NODE:
        return
    st = _js(f"console.log(JSON.stringify(S.gbStatus({json.dumps(_ligne())},'fr')))")
    assert st["sure"] and st["label"] == "sûr" and st["reasons"] == []


def test_element_non_lu_jamais_sur():
    if not NODE:
        return
    r = _ligne(); r["runs_detail"][1]["element"] = None
    st = _js(f"console.log(JSON.stringify(S.gbStatus({json.dumps(r)},'fr')))")
    assert not st["sure"] and "élément non lu (run 2)" in st["reasons"]


def test_a_verifier_raisons_et_en():
    if not NODE:
        return
    r = _ligne(confidence="a_verifier", rank=None, score={"total": 189, "runs": [189]},
               runs_detail=[{"element": "fire", "damage": None, "damage_exact": None, "score_source": "titre"}])
    st = _js(f"console.log(JSON.stringify(S.gbStatus({json.dumps(r)},'en')))")
    assert not st["sure"] and st["label"] == "to verify"
    assert "only one run found" in st["reasons"] and "damage not read (run 1)" in st["reasons"] and "score read from the title only (run 1)" in st["reasons"]


def test_a_verifier_sans_raison_structuree_reste_marque():
    if not NODE:
        return
    r = _ligne(confidence="a_verifier", rank=None)
    r["runs_detail"][1]["damage_exact"] = True
    st = _js(f"console.log(JSON.stringify(S.gbStatus({json.dumps(r)},'fr')))")
    assert not st["sure"] and st["reasons"] == ["vérification en cours"]


def test_degats_exacts_ou_approximatifs():
    if not NODE:
        return
    rd = _ligne()["runs_detail"]
    out = _js(f"console.log(JSON.stringify([S.gbDamage({json.dumps(rd[0])},fmt),S.gbDamage({json.dumps(rd[1])},fmt),S.gbDamage({{damage:null}},fmt),S.gbDamageTotal({json.dumps(rd)},fmt)]))")
    assert out[0]["text"] == "10" and out[0]["exact"]
    assert out[1]["text"].startswith("≈") and not out[1]["exact"]
    assert out[2]["text"] == "—"
    assert out[3]["text"] == "≈ 15"      # un run approximatif : total jamais exact


def test_ordre_surs_puis_a_verifier():
    if not NODE:
        return
    rows = [_ligne(confidence="a_verifier", rank=None, score={"total": 400, "runs": [200, 200]}), _ligne(rank=2), _ligne(rank=1)]
    ordre = _js(f"console.log(JSON.stringify(S.gbOrder({json.dumps(rows)},'fr').map(r=>r.rank)))")
    assert ordre == [1, 2, None]


def test_donnees_reelles_gb_aucune_ligne_sans_element_sure():
    if not NODE:
        return
    f = RACINE / "data/runs/2026-12-03/gb.json"
    if not f.exists():
        return
    rows = json.loads(f.read_text(encoding="utf-8"))
    out = _js(f"console.log(JSON.stringify(S.gbOrder({json.dumps(rows)},'fr').map(r=>[r.player,r._st.sure])))")
    for nom, sure in out:
        row = next(r for r in rows if r["player"] == nom)
        if sure:
            assert row["confidence"] == "sur" and all(d["element"] for d in row["runs_detail"])


def test_pages_site_noindex_et_statuts_present():
    sys.path.insert(0, str(RACINE / "pipeline"))
    import check_site
    assert check_site.verifier(RACINE) == []
    assert (RACINE / "site/statuts.html").exists() and (RACINE / "site/statut.js").exists()


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("OK")
