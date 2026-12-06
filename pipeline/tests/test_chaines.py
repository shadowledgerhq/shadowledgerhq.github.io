"""06/12 : suivi automatique des chaînes des auteurs de runs (pipeline/chaines.py)."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import chaines  # noqa: E402
import pc_rejets  # noqa: E402
from donnees import Donnees, charger_config  # noqa: E402
from youtube import ApiYouTube, recherche  # noqa: E402

CONFIG = charger_config()


def base(tmp_path):
    d = Donnees(tmp_path)
    d.ecrire("channels.json", [{"channel_id": "UCsuivie", "name": "Suivie", "uploads_playlist": "UUsuivie",
                                "added_at": "2026-11-14", "source": "auto"}])
    # semaine ancienne : run classée ; semaine courante : run « à vérifier » (rang nul) de ZORO
    d.ecrire("runs/2026-11-26/poc.json", [{"channel_id": "UCancien", "channel": "Ancien", "rank": 1}])
    d.ecrire("runs/2026-12-03/gb.json", [{"channel_id": "UCzoro", "channel": "ZORO", "rank": None,
                                          "confidence": "a_verifier"},
                                         {"channel_id": "UCsuivie", "channel": "Suivie", "rank": 2}])
    d.ecrire("runs/2026-12-03/_videos.json", {"v9": {"channel_id": "UCfini", "channel_title": "Fini"}})
    d.ecrire("processed.json", {
        "v1": {"channel_id": "UClive", "status": "rejete"},         # live / hors sujet : pas un auteur de run
        "v2": {"channel_id": "UCattente", "status": "en_cours"},    # pas encore lue : suivie après lecture
        "v9": {"channel_id": "UCfini", "status": "termine"},
    })
    return d


def test_auteurs_toutes_semaines_tout_rang(tmp_path):
    d = base(tmp_path)
    a = chaines.auteurs_de_runs(d)
    assert a == {"UCancien": "Ancien", "UCzoro": "ZORO", "UCsuivie": "Suivie", "UCfini": "Fini"}


def test_ajout_sans_doublon_et_idempotent(tmp_path):
    d = base(tmp_path)
    ajoutes = chaines.suivre_auteurs(d, "2026-12-06")
    assert sorted(ajoutes) == ["UCancien", "UCfini", "UCzoro"]
    ch = d.channels()
    assert [c["channel_id"] for c in ch].count("UCsuivie") == 1
    zoro = next(c for c in ch if c["channel_id"] == "UCzoro")
    assert zoro == {"channel_id": "UCzoro", "name": "ZORO", "uploads_playlist": "UUzoro",
                    "added_at": "2026-12-06", "source": "auto"}
    assert not {"UClive", "UCattente"} & {c["channel_id"] for c in ch}
    assert chaines.suivre_auteurs(d, "2026-12-07") == []


def _api(pages):
    def http(url):
        if "playlistItems" in url:
            return pages
        if "search" in url:
            return {"items": []}
        ids = url.split("id=")[1].split("&")[0].split("%2C")
        return {"items": [{"id": i, "snippet": {"channelId": "UCzoro", "title": TITRES[i], "description": "",
                                                "publishedAt": "2026-12-06T11:03:02Z", "liveBroadcastContent": "none"},
                           "contentDetails": {"duration": "PT4M"}} for i in ids]}
    return ApiYouTube("x", 6000, http=http)


TITRES = {"run": "DRAGO 120T GB RUN", "autre": "My new gaming setup"}


def test_chaine_suivie_filtree_par_date_puis_lue_normalement():
    pages = {"items": [
        {"contentDetails": {"videoId": "run", "videoPublishedAt": "2026-12-06T11:03:02Z"}},
        {"contentDetails": {"videoId": "autre", "videoPublishedAt": "2026-12-06T10:00:00Z"}},
        {"contentDetails": {"videoId": "vieille", "videoPublishedAt": "2026-11-20T10:00:00Z"}},   # hors semaine
    ]}
    debut = datetime(2026, 12, 3, tzinfo=timezone.utc)
    fin = datetime(2026, 12, 10, tzinfo=timezone.utc)
    config = {**CONFIG, "queries": {}}
    r = recherche(_api(pages), debut, fin, config, [{"channel_id": "UCzoro", "uploads_playlist": "UUzoro"}], set())
    assert set(r["videos"]) == {"run", "autre"}            # la vidéo d'avant la semaine n'est même pas demandée
    assert r["videos"]["run"]["mode_guess"] == ["gb"]
    assert r["videos"]["autre"]["mode_guess"] == []
    # vidéo hors sujet d'une chaîne suivie : écartée par le préfiltre avant tout téléchargement par le PC
    entree = {"channel_id": "UCzoro", "status": "en_cours", "pc_needed": True, "pc": {"tri2": "fait"}}
    assert pc_rejets.sans_mode("autre", r["videos"]["autre"], entree, [], CONFIG)
    assert not pc_rejets.sans_mode("run", r["videos"]["run"], entree, [], CONFIG)
