"""Nouveautés à signaler (17/12) : lit data/veille/a_traiter.md (+ textes/ s'ils existent), les vidéos d'un mode sans règle de la
semaine et les rejets/avertissements BOT, puis écrit data/veille/nouveautes.md. Le contrôle de 08h30 le lit : tout contenu = ligne
« NOUVEAUTÉS » dans le verdict et dans « À signaler au chat central ». Gratuit, sans réseau.
Usage : python3 tools/nouveautes.py [jours=2]"""
import json, os, re, sys, datetime, glob
JOURS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
lim = (datetime.date.today() - datetime.timedelta(days=JOURS)).isoformat()
MOTS = re.compile(r"elemental advantage|battlefield of time|guild boss|recommended element|season|removed|retir", re.I)
out = []
if os.path.exists("data/veille/a_traiter.md"):
    for l in open("data/veille/a_traiter.md", encoding="utf-8"):
        m = re.match(r"- (\d{4}-\d\d-\d\d) · \*\*(.+?)\*\* · (.*)\[(.+?)\]\((\S+?)\)", l)
        if not m or m.group(1) < lim: continue
        extrait = ""
        i = m.group(5).rstrip("/").rsplit("/", 1)[-1]
        f = f"data/veille/textes/{i}.txt"
        if os.path.exists(f):
            t = " ".join(open(f, encoding="utf-8").read().split())
            hits = [t[max(0, x.start() - 60):x.end() + 120] for x in MOTS.finditer(t)][:3]
            extrait = " … ".join(hits) if hits else t[:200]
        out.append(f"- [{m.group(2)}] {m.group(4)} ({m.group(1)}) {m.group(5)}" + (f"\n  > {extrait}" if extrait else "\n  > texte non enregistré (lire la notice)"))
semaine = sorted(glob.glob("data/runs/20*"))[-1:] or [""]
b = f"{semaine[0]}/bot.json"
if os.path.exists(b):
    for r in json.load(open(b, encoding="utf-8")):
        if r.get("confidence") != "sur":
            out.append(f"- [BOT {os.path.basename(semaine[0])}] {r['video_id']} à vérifier : {r.get('notes')}")
head = f"# Nouveautés à signaler (calculé le {datetime.date.today().isoformat()}, fenêtre {JOURS} j)\n\n"
open("data/veille/nouveautes.md", "w", encoding="utf-8").write(head + ("\n".join(out) + "\n" if out else "Aucune nouveauté.\n"))
print(len(out), "nouveauté(s)")
