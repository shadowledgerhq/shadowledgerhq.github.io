"""Veille des notes officielles Netmarble (forum EN) : « Developer Notes » (13), « Updates » (14) et « Notices » (32 : équilibrages, aperçus).
Compare avec data/veille/netmarble.json, écrit les nouveautés dans data/veille/a_traiter.md. Gratuit (Playwright, pas d'API payante).
Usage : python3 tools/veille_netmarble.py   (pip install playwright ; playwright install chromium ; ou CHROMIUM_PATH)
Sortie : code 0 ; imprime NOUVEAU: <titre> <url> pour chaque nouvelle note."""
import json, os, re, sys, datetime
from playwright.sync_api import sync_playwright
BASE = "https://forum.netmarble.com/slv_en"
BOARDS = {"13": "Developer Notes", "14": "Updates", "32": "Notices"}
ETAT, RAPPORT = "data/veille/netmarble.json", "data/veille/a_traiter.md"
def lire(page, b):
    page.goto(f"{BASE}/list/{b}/1", wait_until="networkidle", timeout=90000)
    out = []
    for li in page.query_selector_all("li"):
        a = li.query_selector(f'a[href*="/slv_en/view/{b}/"]')
        if not a: continue
        txt = " ".join((li.text_content() or "").split())
        m = re.search(r"([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})", txt)
        date = None
        m2 = re.search(r"\b(20\d{2})[-./](\d{1,2})[-./](\d{1,2})\b", txt)      # 2026.12.03 / 2026-12-03
        if m2:
            try: date = datetime.date(int(m2.group(1)), int(m2.group(2)), int(m2.group(3))).isoformat()
            except ValueError: pass
        if not date and m:
            d = m.group(1).replace(".", "")
            for f in ("%b %d, %Y", "%B %d, %Y"):
                try: date = datetime.datetime.strptime(d, f).date().isoformat(); break
                except ValueError: pass
        out.append({"id": a.get_attribute("href").rstrip("/").split("/")[-1], "board": b, "url": "https://forum.netmarble.com" + a.get_attribute("href"),
                    "titre": " ".join(a.inner_text().split()), "date": date})
    seen, res = set(), []
    for x in out:
        if x["id"] not in seen: seen.add(x["id"]); res.append(x)
    return res
TEXTES = "data/veille/textes"
def lire_textes(page, ids_urls, limite=12):
    """17/12 : la veille ne gardait que le titre ; le texte intégral des notes à traiter est maintenant enregistré
    (data/veille/textes/<id>.txt) pour que l'analyse n'ait pas besoin d'ouvrir le forum (bloqué dans les threads cloud)."""
    os.makedirs(TEXTES, exist_ok=True)
    n = 0
    for i, url in ids_urls:
        f = f"{TEXTES}/{i}.txt"
        if os.path.exists(f) or n >= limite: continue
        try:
            page.goto(url, wait_until="networkidle", timeout=90000); page.wait_for_timeout(5000)
            txt = page.inner_text("body").strip()
            if len(txt) > 200: open(f, "w", encoding="utf-8").write(url + "\n" + txt + "\n"); n += 1
        except Exception as e:
            print("texte non lu", i, e)
def a_traiter_recents(jours=3):
    """(id, url) des notes forum listées dans a_traiter.md depuis moins de `jours` jours."""
    if not os.path.exists(RAPPORT): return []
    lim = (datetime.date.today() - datetime.timedelta(days=jours)).isoformat()
    out = []
    for l in open(RAPPORT, encoding="utf-8"):
        m = re.match(r"- (\d{4}-\d\d-\d\d) · .*\]\((https://forum\.netmarble\.com/\S+/view/\d+/(\d+))\)", l)
        if m and m.group(1) >= lim: out.append((m.group(3), m.group(2)))
    return out
def main():
    kw = {"executable_path": os.environ["CHROMIUM_PATH"]} if os.environ.get("CHROMIUM_PATH") else {}
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox"], **kw); page = br.new_page()
        lus = [x for b in BOARDS for x in lire(page, b)]
        nouv_ids = [(x["id"], x["url"]) for x in lus if x["id"] not in (json.load(open(ETAT, encoding="utf-8"))["notes"] if os.path.exists(ETAT) else {})]
        lire_textes(page, nouv_ids + a_traiter_recents()); br.close()
    if not lus: print("ERREUR : aucune note lue (page changée ?)"); sys.exit(1)
    connus = json.load(open(ETAT, encoding="utf-8")) if os.path.exists(ETAT) else {"notes": {}}
    premiere = not connus["notes"]
    nouvelles = [x for x in lus if x["id"] not in connus["notes"]]
    now = datetime.date.today().isoformat()
    for x in lus:
        connus["notes"].setdefault(x["id"], {**x, "vu_le": now})
        if x["date"] and not connus["notes"][x["id"]].get("date"): connus["notes"][x["id"]]["date"] = x["date"]
    connus["derniere_verification"] = now
    json.dump(connus, open(ETAT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if nouvelles and not premiere:
        L = open(RAPPORT, encoding="utf-8").read() if os.path.exists(RAPPORT) else ""
        add = "".join(f"- {now} · **{BOARDS[x['board']]}** · {x['date'] or 'date non lue (à vérifier), vue le ' + now} · [{x['titre']}]({x['url']}) — à traiter (discussion 9)\n" for x in nouvelles)
        head = "# Veille Netmarble : notes à traiter\nLigne supprimée une fois la note intégrée à `patches.json`.\n\n"
        open(RAPPORT, "w", encoding="utf-8").write(head + add + L.replace(head, ""))
        for x in nouvelles: print("NOUVEAU:", x["titre"], x["url"])
    else: print("Rien de nouveau." if not premiere else f"Première lecture : {len(lus)} notes enregistrées.")
main()
