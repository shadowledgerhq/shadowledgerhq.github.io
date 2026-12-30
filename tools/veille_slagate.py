"""Veille slagate.com : repère les nouveaux liens (patchs, news, bases) de la page d'accueil.
État : data/veille/slagate.json ; nouveautés ajoutées à data/veille/a_traiter.md (« à vérifier »). Gratuit (Playwright)."""
import json, os, re, sys, datetime
from playwright.sync_api import sync_playwright
URL, HOTE, ETAT, RAPPORT = "https://www.slagate.com/", "https://www.slagate.com/", "data/veille/slagate.json", "data/veille/a_traiter.md"
def canonique(h):
    """29/12 : slagate a ajouté les pages localisées (/en, /ko, /ja ; le français reste sans préfixe). Même page = même adresse."""
    return re.sub(r"^(https://www\.slagate\.com)/(?:en|fr|ko|ja)(?=[/#?]|$)", r"\1", h)


def main():
    kw = {"executable_path": os.environ["CHROMIUM_PATH"]} if os.environ.get("CHROMIUM_PATH") else {}
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox"], **kw); page = br.new_page()
        page.goto(URL, wait_until="networkidle", timeout=90000)
        liens = {}
        for a in page.query_selector_all("a[href]"):
            h = a.evaluate("e => e.href"); t = " ".join(a.inner_text().split())
            im = a.query_selector("img[alt]")
            if not t and im: t = (im.get_attribute("alt") or "").strip()
            if not t: t = h.rsplit("/", 1)[-1]
            h = canonique(h)
            if h.startswith(HOTE) and h.rstrip("/") != HOTE.rstrip("/"): liens[h] = t[:140]
        br.close()
    if not liens: print("ERREUR : aucun lien lu (site changé ?)"); sys.exit(1)
    connus = json.load(open(ETAT, encoding="utf-8")) if os.path.exists(ETAT) else {"liens": {}}
    premiere = not connus["liens"]; now = datetime.date.today().isoformat()
    nouveaux = {h: t for h, t in liens.items() if h not in connus["liens"]}
    for h, t in liens.items(): connus["liens"].setdefault(h, {"titre": t, "vu_le": now})
    connus["derniere_verification"] = now
    json.dump(connus, open(ETAT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if nouveaux and not premiere:
        L = open(RAPPORT, encoding="utf-8").read() if os.path.exists(RAPPORT) else ""
        head = "# Veille Netmarble : notes à traiter\nLigne supprimée une fois la note intégrée à `patches.json`.\n\n"
        add = "".join(f"- {now} · **slagate.com** · [{t}]({h}) — à vérifier (source : slagate.com)\n" for h, t in nouveaux.items())
        open(RAPPORT, "w", encoding="utf-8").write(head + add + L.replace(head, ""))
        for h, t in nouveaux.items(): print("NOUVEAU:", t, h)
    else: print("Rien de nouveau." if not premiere else f"Première lecture : {len(liens)} liens.")
main()
