"""Suivi automatique des chaînes des auteurs de runs (06/12).

Avant : seule une chaîne avec une run CLASSÉE (rang non nul) de la semaine calculée était ajoutée à
`data/channels.json`. Un auteur dont les runs restaient « à vérifier » (rang nul) ou d'une autre semaine
n'était jamais suivi, et ses vidéos aux titres sans mot-clé de recherche étaient ratées (ZORO, 06/12).

Maintenant : toute chaîne ayant au moins une ligne dans un classement `data/runs/<semaine>/<clé>.json`
(toutes semaines, tout rang, toute confiance), ou une vidéo `termine` dans processed.json, est suivie.
Les chaînes de vidéos seulement rejetées (live, hors sujet, pas de score…) ne le sont pas : ce ne sont pas
des auteurs de runs. Les vidéos des chaînes suivies passent ensuite par la lecture normale (fenêtre de la
semaine, tri 1, préfiltre `sans_mode` du PC) : rien n'est classé sans lecture.
"""


def auteurs_de_runs(d):
    """{channel_id: nom} des auteurs d'au moins une run lue (classements de toutes les semaines,
    puis vidéos `termine` de processed.json)."""
    auteurs = {}
    dossier = d.data / "runs"
    if dossier.exists():
        for semaine in sorted(p for p in dossier.iterdir() if p.is_dir()):
            for f in sorted(semaine.glob("*.json")):
                if f.stem.startswith("_"):
                    continue
                lignes = d.lire(f"runs/{semaine.name}/{f.name}", [])
                for l in lignes if isinstance(lignes, list) else []:
                    cid = isinstance(l, dict) and l.get("channel_id")
                    if cid and cid.startswith("UC"):
                        auteurs.setdefault(cid, l.get("channel") or "")
    noms = {}
    for p, v in d.processed().items():
        cid = v.get("channel_id") or ""
        if v.get("status") == "termine" and cid.startswith("UC") and cid not in auteurs:
            if not noms:      # noms des chaînes : _videos.json de chaque semaine (lu une seule fois)
                for s in (dossier.iterdir() if dossier.exists() else []):
                    for m in (d.lire(f"runs/{s.name}/_videos.json", {}) or {}).values():
                        if isinstance(m, dict) and m.get("channel_id"):
                            noms[m["channel_id"]] = m.get("channel_title") or ""
            auteurs[cid] = noms.get(cid, "")
    return auteurs


def suivre_auteurs(d, date, channels=None):
    """Ajoute à channels.json (source `auto`) chaque auteur de run non suivi. Retourne la liste des
    channel_id ajoutés. `channels` : liste déjà chargée (modifiée en place), sinon lue et écrite ici."""
    ecrire = channels is None
    channels = d.channels() if channels is None else channels
    connues = {c.get("channel_id") for c in channels}
    ajoutes = []
    for cid, nom in auteurs_de_runs(d).items():
        if cid in connues:
            continue
        connues.add(cid)
        channels.append({"channel_id": cid, "name": nom, "uploads_playlist": "UU" + cid[2:],
                         "added_at": date, "source": "auto"})
        ajoutes.append(cid)
    if ecrire and ajoutes:
        d.ecrire("channels.json", channels)
    return ajoutes
