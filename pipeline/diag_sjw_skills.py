"""Diagnostic (SPEC_ETAPE2 v16-v17) : fait lire les 14 tuiles de `docs/essais/builds/verites_sjw_skills.json` par la méthode « famille + élément »
(`sjw_glyphes.reconnaitre_sjw`) et compare à la vérité : juste / null / FAUSSE. Critère d'adoption : >= 80 % justes, les 3 « forte », zéro fausse.
Usage : `python3 pipeline/diag_sjw_skills.py [--brut]` depuis la racine du dépôt (`--brut` : trois mesures de la vraie famille et du meilleur concurrent)."""
import os, sys, json
RAC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builds, icones, sjw_glyphes
from PIL import Image


def mesurer(brut=False):
    cfg = builds.charger_config()
    banque, db = icones.Banque(builds.RACINE), builds.charger_db()["sjw_skills"]
    verites = json.load(open(os.path.join(RAC, "docs/essais/builds/verites_sjw_skills.json"), encoding="utf-8"))["tuiles"]
    lignes, justes, fausses, forte_ok = [], 0, 0, 0
    for t in verites:
        im = Image.open(os.path.join(RAC, t["image"])).convert("RGB")
        rec = im if t.get("recadrage") else icones.recadrer(im, cfg["zones"][t["mode"]]["competences"]["sjw"]["skills"][t["slot"]])   # recadrage: true = l'image est déjà la tuile
        r = sjw_glyphes.reconnaitre_sjw(rec, t["slot"], banque, db, cfg)
        etat = "juste" if r["id"] == t["id"] else ("null" if r["id"] is None else "FAUSSE")
        justes += etat == "juste"; fausses += etat == "FAUSSE"; forte_ok += etat == "juste" and t.get("confiance") == "forte"
        lignes.append((t["slot"], t["id"], t.get("confiance"), etat, r))
    return lignes, justes, fausses, forte_ok, len(verites)


if __name__ == "__main__":
    lignes, justes, fausses, forte_ok, n = mesurer()
    for slot, ident, conf, etat, r in lignes:
        print(f"{etat:6} {slot:8} {ident[:34]:34} -> {str(r['id'])[:30]:30} fam={str(r['famille'])[:20]:20} el={r['element']} score={r['score']} marge={r['marge']} {r['note'] or ''}")
    print(f"justes {justes}/{n} ({100 * justes // n} %), fausses {fausses}, forte justes {forte_ok}/{sum(1 for l in lignes if l[2] == 'forte')}")
    sys.exit(1 if fausses else 0)
