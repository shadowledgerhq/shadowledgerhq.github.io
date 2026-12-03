"""v53 : filtre avant téléchargement (vidéo sans mode ni score) — pc_rejets.sans_mode."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pc_rejets  # noqa: E402
from donnees import charger_config  # noqa: E402

CONFIG = charger_config()


def meta(titre, modes=()):
    return {"video_id": "v", "title": titre, "mode_guess": list(modes)}


def entree(**pc):
    return {"channel_id": "UCX", "status": "en_cours", "pc_needed": True, "pc": {"tri2": "fait", **pc}}


def test_videos_hors_sujet_de_la_semaine_filtrees():
    for titre in ('"BOSS FEELOCK LVL 50 IN AZUR PROMILIA"', '"SOLO LEVELING ARISE" F2P GUIDE: UNSTABLE DUNGEON TIER 50 "KASAKA"',
                  "무과금 세미오토 군주의 화랑 3관문 레기아 화속성 / F2P Semi-Auto Monarch Gallery 3 Legia Fire"):
        assert pc_rejets.sans_mode("v", meta(titre), entree(), [], CONFIG), titre


def test_runs_gardees():
    assert not pc_rejets.sans_mode("v", meta("96.3 T Dark team (Guild Boss) - 205 rc guide !!", ["gb"]), entree(), [], CONFIG)
    # mots-clés actuels relus sur le titre (vidéo trouvée avant l'ajout des mots pt)
    assert not pc_rejets.sans_mode("v", meta("Score: 15,3T - Rage: 172 - Chefe da Guilda, Dargo"), entree(), [], CONFIG)


def test_score_dans_la_miniature_ou_le_texte_garde_la_video():
    lec = [{"video_id": "v", "score": 169, "score_source": "miniature"}]
    assert not pc_rejets.sans_mode("v", meta("F2P SUMMON"), entree(), lec, CONFIG)


def test_jamais_apres_un_ecran_de_jeu_ni_sur_relecture_ni_chaine_exceptee():
    m = meta("F2P SUMMON")
    assert not pc_rejets.sans_mode("v", m, entree(ecran_jeu=True), [], CONFIG)
    assert not pc_rejets.sans_mode("v", m, entree(tri3="fait"), [], CONFIG)
    assert not pc_rejets.sans_mode("v", m, {**entree(), "relecture_manuelle": 1}, [], CONFIG)
    cfg = {**CONFIG, "pc": {**CONFIG["pc"], "prefiltre": {"chaines_toujours": ["UCX"]}}}
    assert not pc_rejets.sans_mode("v", m, entree(), [], cfg)
    cfg = {**CONFIG, "pc": {**CONFIG["pc"], "prefiltre": {"sans_mode": False}}}
    assert not pc_rejets.sans_mode("v", m, entree(), [], cfg)
