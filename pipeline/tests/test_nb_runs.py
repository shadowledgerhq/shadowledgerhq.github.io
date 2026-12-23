"""23/12 (Alexis) : 1 ou 2 runs au GB ? Cas réels de la semaine du 17/12 (titres et chapitres tels quels)."""
import classement
import nb_runs
from donnees import charger_config

CONFIG = charger_config()
PHOENIX = {"title": "13.21T QUEEN ANT (315 RC)! Dark 6.99T + Light 6.22T | Solo Leveling: Arise",
           "chapitres": [[0, "Queen Ant 13.21T (315 RC) Hook & Light Team Setup"], [30, "Light Team Run vs. Queen Ant (157 RC / 6.22T)"],
                         [259, "Dark Team Setup"], [279, "Dark Team Run vs. Queen Ant (158 RC / 6.99T)"]]}
SNG = {"title": "Guild Boss ANT QUEEN 🐜👑| Dark🌠 Light⭐- RC: 405 | Solo Leveling: Arise",
       "chapitres": [[0, "Intro"], [5, "Dark"], [272, "Light"], [549, "Gems&Armory&Figures"]]}


def results(t, rc, degats, conf="sur", n=3):
    return {"video_id": "v", "mode": "gb", "t": t, "score": rc, "damage": degats, "score_source": "video-complete",
            "confidence": conf, "detail": {"n_images": n}}


def signaux(video, lectures=()):
    return [k for k, _ in nb_runs.annonces(video, list(lectures), CONFIG)]


def test_signaux_texte_sans_aucun_ecran():
    assert signaux(PHOENIX) == ["total_rc", "somme", "chapitres", "titre"]
    assert signaux(SNG) == ["total_rc", "chapitres", "titre"]


def test_une_seule_run_sans_signal():
    assert not signaux({"title": "203 RC Ant Queen Dark Guild Boss F2p Guide!", "chapitres": [[0, "Dark Gb Build"], [51, "Ant Queen"]]})
    assert not signaux({"title": "101 T Light team (Guild boss) -  203 rc guide !!"})


def test_ecrans_distincts():
    deux = [results(231, 201, 88), results(219, 209, 136)]            # Yuta : 2 écrans montés à la suite, tous deux sûrs
    assert len(nb_runs.ecrans_distincts(deux)) == 2
    assert len(nb_runs.ecrans_distincts([results(384, 170, 153), results(400, 173, 185, "a_verifier", 1)])) == 1
    assert len(nb_runs.ecrans_distincts([results(918, 183, 33), results(920, 188, 39, "a_verifier")])) == 1   # même écran mal relu
    assert len(nb_runs.ecrans_distincts([results(1020, 201, 91), results(1059, 33, 1)])) == 1


def test_contradiction_et_total():
    une = [{"video_id": "v", "score": 158}]
    assert "2 runs annoncées" in nb_runs.controler(une, {"v": PHOENIX}, [], CONFIG)[0]
    ok = [{"video_id": "v", "score": 158}, {"video_id": "v", "score": 157}]
    assert not nb_runs.controler(ok, {"v": PHOENIX}, [], CONFIG)
    faux = [{"video_id": "v", "score": 158}, {"video_id": "v", "score": 151}]
    assert "315 RC" in nb_runs.controler(faux, {"v": PHOENIX}, [], CONFIG)[0]


def test_element_des_chapitres():
    ch = PHOENIX["chapitres"]
    assert nb_runs.element_du_chapitre(ch, 254, 157, CONFIG) == "light"
    assert nb_runs.element_du_chapitre(ch, 502, 158, CONFIG) == "dark"
    assert nb_runs.element_du_chapitre(SNG["chapitres"], 218, 209, CONFIG) == "dark"
    assert nb_runs.element_du_chapitre(SNG["chapitres"], 600, 209, CONFIG) is None


def test_element_des_chapitres_ne_rend_pas_sur():
    r = {"mode": "gb", "exact": True, "confidence": "sur", "score": 158, "damage": 5, "video_id": "v", "channel_id": "c", "t": 1,
         "team": None, "element": "dark", "element_source": "chapitre", "score_source": "video-complete", "notes": [], "detail": {}}
    assert not classement.ligne_joueur([r], "gb", CONFIG)[1]


def test_relecture_sans_resultat_ne_perd_rien():
    """23/12 : la relecture prioritaire avait effacé les 2 runs de t2IhxFCiAkw."""
    import fusion_pc
    a, b = results(254, 157, 62, "a_verifier"), results(502, 158, 69)
    assert fusion_pc.garder_anciennes([], [a, b]) == [a, b]
    neuve = results(503, 158, 69)
    assert fusion_pc.garder_anciennes([neuve], [a, b]) == [neuve, a]      # la 2e run non relue est gardée
