"""Contrôle d'affichage du site avec Playwright (docs/SPEC_SITE.md §6). Gratuit : Chromium sans tête, site servi en local.

Usage : python3 pipeline/check_site_pw.py [--rapport site/_controle.md] [--largeur 360]
Prérequis : pip install playwright ; playwright install chromium (ou PLAYWRIGHT_CHROMIUM = chemin d'un Chromium existant).
Le site est servi par http.server sur la racine du dépôt (adresse locale, jamais en ligne). Les requêtes vers d'autres hôtes sont bloquées.
Écrit le rapport `site/_controle.md` (non publié : retiré avant le déploiement). Code de sortie 1 s'il y a un échec.
`pipeline/check_site.py` (noindex / robots.txt) reste le contrôle de « rien de public » ; ici le meta noindex est revérifié par page."""
import functools
import http.server
import json
import os
import re
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
MODES = ["poc", "bot", "gb"]
RESEAUX = ["youtube.com/@shadowledger_hq", "tiktok.com/@shadowledger_hq", "x.com/shadowledger_hq", "instagram.com/shadowledger_hq"]
MOTS_FR = ["Semaine", "Rang", "Joueur"]          # mots témoins : absents de la version EN
NOINDEX = re.compile(r'<meta\s+[^>]*name=["\']robots["\'][^>]*content=["\'][^"\']*noindex', re.I)
JS_MESURE = """() => {
  const vis = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const q = s => [...document.querySelectorAll(s)].filter(vis);
  return {
    liens: q('a[href]').length, lignes: q('tr').length, titres: q('h1,h2,h3').length,
    blocs: q('.card, section, details, .banner, .empty').length,
    vides: [...document.querySelectorAll('[data-t]')].filter(e => !e.textContent.trim()).map(e => e.dataset.t),
    texte: document.body.innerText,
    defil: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""


class _Silencieux(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def servir(racine):
    h = functools.partial(_Silencieux, directory=str(racine))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class Rapport:
    def __init__(self):
        self.lignes, self.echecs = [], []

    def ok(self, page, txt):
        self.lignes.append(("OK", page, txt))

    def ko(self, page, txt):
        self.lignes.append(("ÉCHEC", page, txt))
        self.echecs.append(f"{page} : {txt}")


def semaine_recente(racine):
    idx = json.loads((racine / "data/runs/index.json").read_text(encoding="utf-8"))
    sem = sorted(idx["weeks"], key=lambda w: w["week"], reverse=True)
    return sem[0] if sem else None


def lignes_classees(racine, semaine, mode):
    f = racine / "data/runs" / semaine / f"{mode}.json"
    rows = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    ok = [r for r in rows if r.get("confidence") == "sur" and r.get("rank") is not None]
    if mode == "gb":   # GB : sans élément lu, jamais « sûr » (site/statut.js)
        ok = [r for r in ok if r.get("runs_detail") and all(d.get("element") is not None for d in r["runs_detail"])]
    return sorted(ok, key=lambda r: r["rank"])


def ouvrir(browser, base, largeur, lang, erreurs, page_rel, hash_=""):
    """Nouveau contexte (langue forcée par localStorage et hash), mobile par défaut ; erreurs JS et ressources locales en échec collectées."""
    ctx = browser.new_context(viewport={"width": largeur, "height": 800}, locale="fr-FR" if lang == "fr" else "en-GB")
    ctx.add_init_script(f"try{{localStorage.setItem('sl_lang','{lang}')}}catch(e){{}}")
    ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
    page = ctx.new_page()
    page.on("pageerror", lambda e: erreurs.append(f"erreur JavaScript : {e}"))
    page.on("console", lambda m: erreurs.append(f"console.error : {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
    page.on("response", lambda r: erreurs.append(f"HTTP {r.status} : {r.url[len(base):]}") if r.url.startswith(base) and r.status >= 400 else None)
    page.on("requestfailed", lambda r: erreurs.append(f"requête échouée : {r.url[len(base):]}") if r.url.startswith(base) else None)
    page.goto(f"{base}/site/{page_rel}{hash_}", wait_until="networkidle")
    return ctx, page


def controler(racine=RACINE, largeur=360, chromium=None):
    from playwright.sync_api import sync_playwright
    rap = Rapport()
    srv = servir(racine)
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    pages = sorted(p.name for p in (racine / "site").glob("*.html"))
    sem = semaine_recente(racine)
    with sync_playwright() as pw:
        exe = chromium or os.environ.get("PLAYWRIGHT_CHROMIUM")
        browser = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        mesures = {}
        for nom in pages:
            html = (racine / "site" / nom).read_text(encoding="utf-8", errors="replace")
            rap.ok(nom, "meta noindex présent") if NOINDEX.search(html) else rap.ko(nom, "<meta name=\"robots\" content=\"noindex\"> absent")
            for lang in ("fr", "en"):
                err = []
                ctx, page = ouvrir(browser, base, largeur, lang, err, nom, f"#lang={lang}")
                page.wait_for_timeout(300)
                m = page.evaluate(JS_MESURE)
                mesures[(nom, lang)] = m
                tag = f"{nom} [{lang}]"
                rap.ok(tag, "chargement sans erreur") if not err else rap.ko(tag, "; ".join(sorted(set(err))[:4]))
                rap.ok(tag, f"largeur {largeur} px sans défilement horizontal") if m["defil"] <= 0 else rap.ko(tag, f"défilement horizontal de {m['defil']} px à {largeur} px")
                soc = page.eval_on_selector_all("footer a[href]", "els => els.map(e => e.href)")
                manque = [r for r in RESEAUX if not any(r in h for h in soc)]
                rap.ok(tag, "pied de page : 4 liens réseaux") if not manque else rap.ko(tag, "liens réseaux absents : " + ", ".join(manque))
                for sel, lib in (("footer a[href*='retrait']", "Demande de retrait"), ("footer a[href*='mentions-legales']", "Mentions légales")):
                    if nom in ("retrait.html", "mentions-legales.html") and sel.split("*='")[1].startswith(nom.split(".")[0].split("-")[0]):
                        continue                              # la page est son propre lien
                    liens = page.eval_on_selector_all(sel, "els => els.map(e => e.href)")
                    if not liens:
                        rap.ko(tag, f"lien « {lib} » absent du pied de page")
                        continue
                    r = ctx.request.get(liens[0])
                    rap.ok(tag, f"lien « {lib} » répond") if r.status == 200 else rap.ko(tag, f"lien « {lib} » : HTTP {r.status}")
                if lang == "en":
                    mots = [w for w in MOTS_FR if re.search(rf"\b{w}\b", m["texte"])]
                    rap.ok(tag, "aucun mot témoin FR") if not mots else rap.ko(tag, "texte FR dans la version EN : " + ", ".join(mots))
                rap.ok(tag, "aucun texte vide") if not m["vides"] else rap.ko(tag, "textes vides : " + ", ".join(m["vides"]))
                ctx.close()
            a, b = mesures[(nom, "fr")], mesures[(nom, "en")]
            diff = [f"{k} {a[k]} / {b[k]}" for k in ("liens", "lignes", "titres", "blocs") if a[k] != b[k]]
            rap.ok(nom, "FR = EN (liens, lignes, titres, blocs)") if not diff else rap.ko(nom, "FR ≠ EN : " + ", ".join(diff))

        if sem and "index.html" in pages:
            _controle_index(rap, browser, base, largeur, racine, sem)
            _controle_builds(rap, browser, base, largeur, racine, sem)
        browser.close()
    srv.shutdown()
    return rap


def repli_valide(boards, onglets, actif):
    """Board demandé absent de la semaine : l'onglet actif doit être un board existant, et aucun onglet en trop."""
    if not boards:
        return not actif
    return len(actif) == 1 and actif[0] in boards and all(o in boards for o in onglets)


def _controle_index(rap, browser, base, largeur, racine, sem):
    boards = [b for b in sem["boards"] if b in MODES]
    for lang in ("fr", "en"):
        stats = {}
        for mode in MODES:
            err = []
            ctx, page = ouvrir(browser, base, largeur, lang, err, "index.html", f"#lang={lang}&week={sem['week']}&mode={mode}")
            page.wait_for_selector("#board", state="attached")
            page.wait_for_timeout(300)
            tag = f"index.html [{lang}] {mode.upper()}"
            onglets = [e.lower() for e in page.eval_on_selector_all("#modes button", "els => els.map(e => e.textContent.trim())")]
            if mode == "poc":       # onglets : une seule fois par langue
                manque = [b for b in boards if b not in onglets]
                en_trop = [o for o in onglets if o not in boards]
                if manque or en_trop:
                    rap.ko(f"index.html [{lang}]", f"onglets attendus {boards}, trouvés {onglets}" + (f" (en trop : {en_trop})" if en_trop else "") + (f" (manquants : {manque})" if manque else ""))
                else:
                    rap.ok(f"index.html [{lang}]", f"onglets = boards de la semaine {sem['week']} ({', '.join(b.upper() for b in boards)})")
                bandeau = page.inner_text("#banner").strip() if page.is_visible("#banner") else ""
                rap.ok(f"index.html [{lang}]", "bandeau de semaine présent") if bandeau else rap.ko(f"index.html [{lang}]", "bandeau de semaine absent")
            if mode in boards:
                attendu = lignes_classees(racine, sem["week"], mode)
                lignes = page.query_selector_all("#board tbody tr:not(.pend)")   # GB : les lignes « à vérifier » (.pend) sont dans le même tableau
                if not attendu and mode == "gb" and page.query_selector("#board tbody tr.pend"):
                    rap.ok(tag, "aucune ligne sûre : seules des lignes « à vérifier » sont affichées")
                elif not attendu:
                    vide = page.query_selector("#board .empty")
                    rap.ok(tag, "message « aucune run vérifiée »") if vide and not lignes else rap.ko(tag, "aucune ligne sûre dans le JSON : message vide attendu")
                else:
                    noms = [(l.query_selector_all("td")[1].inner_text().split("\n")[0].strip()) for l in lignes]
                    ref = [r["player"].strip() for r in attendu]
                    if len(lignes) != len(attendu):
                        rap.ko(tag, f"{len(lignes)} ligne(s) affichée(s), {len(attendu)} sûre(s) dans le JSON")
                    elif [n for n in noms] != ref:
                        rap.ko(tag, f"ordre différent du JSON : {noms} ≠ {ref}")
                    else:
                        rap.ok(tag, f"{len(lignes)} ligne(s), même nombre et même ordre que le JSON")
                    sans = [i + 1 for i, l in enumerate(lignes) if not l.query_selector("a[href*='youtube.com/channel/']") or not l.query_selector("a[href*='youtube.com/watch?v=']")]
                    rap.ok(tag, "chaque ligne : lien chaîne et lien vidéo") if not sans else rap.ko(tag, f"lignes sans lien chaîne ou vidéo : {sans}")
                stats[mode] = len(page.query_selector_all("#board tr"))
            else:
                # Board absent de la semaine : le site se replie sur le 1er board existant (index.html, `boards`) ;
                # les lignes affichées sont alors celles de ce board, jamais d'un board absent.
                actif = page.eval_on_selector_all("#modes button[aria-pressed='true']", "els => els.map(e => e.textContent.trim().toLowerCase())")
                if repli_valide(boards, onglets, actif):
                    rap.ok(tag, f"board absent de la semaine : repli sur {actif[0].upper() if actif else '—'}")
                else:
                    rap.ko(tag, f"board absent de la semaine mais l'onglet actif est {actif} (boards : {boards})")
            rap.ok(tag, "sans erreur JavaScript ni 404") if not err else rap.ko(tag, "; ".join(sorted(set(err))[:4]))
            ctx.close()


def _controle_builds(rap, browser, base, largeur, racine, sem):
    for mode in [b for b in sem["boards"] if b in MODES]:
        for r in [x for x in lignes_classees(racine, sem["week"], mode) if x["rank"] <= 10 and x.get("run_id")]:
            err = []
            tag = f"build.html {mode.upper()} #{r['rank']} {r['run_id']}"
            ctx, page = ouvrir(browser, base, largeur, "fr", err, "build.html", f"#week={sem['week']}&board={mode}&run={r['run_id']}&lang=fr")
            page.wait_for_timeout(400)
            # build.html essaie run-1.json et run-2.json : le 2e est facultatif (run unique), son 404 est normal
            err[:] = [e for e in err if not (e.startswith("HTTP 404 : /data/builds/") and e.endswith("-2.json"))]
            if page.query_selector("#body .grid .card"):
                rap.ok(tag, "build affiché")
            elif page.query_selector("#body .empty"):
                rap.ok(tag, "« pas encore de build » affiché")
                err[:] = [e for e in err if not e.startswith("HTTP 404 : /data/builds/")]     # build absent : 404 attendu sur les fichiers de build
            else:
                rap.ko(tag, "ni build ni message « pas encore de build »")
            rap.ok(tag, "sans erreur") if not err else rap.ko(tag, "; ".join(sorted(set(err))[:3]))
            ctx.close()


def ecrire_rapport(rap, chemin, largeur):
    n = len(rap.lignes)
    out = [f"# Contrôle d'affichage du site (Playwright) — {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", "",
           f"Largeur mobile {largeur} px. Spécification : `docs/SPEC_SITE.md` §6. Rapport non publié (retiré avant le déploiement).", "",
           f"**{'ÉCHEC' if rap.echecs else 'OK'}** : {n - len(rap.echecs)} contrôle(s) réussi(s), {len(rap.echecs)} échec(s).", ""]
    if rap.echecs:
        out += ["## Échecs", ""] + [f"- {e}" for e in rap.echecs] + [""]
    out += ["## Détail", "", "| Résultat | Page | Contrôle |", "| --- | --- | --- |"] + [f"| {r} | {p} | {t.replace('|', '/')} |" for r, p, t in rap.lignes]
    Path(chemin).write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    a = sys.argv[1:]
    chemin = Path(a[a.index("--rapport") + 1]) if "--rapport" in a else RACINE / "site/_controle.md"
    largeur = int(a[a.index("--largeur") + 1]) if "--largeur" in a else 360
    rap = controler(RACINE, largeur)
    ecrire_rapport(rap, chemin, largeur)
    print("\n".join(rap.echecs) or "Contrôle d'affichage : OK")
    sys.exit(1 if rap.echecs else 0)
