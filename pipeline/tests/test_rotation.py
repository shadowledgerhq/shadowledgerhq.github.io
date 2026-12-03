"""SPEC_ROTATION v1 : détection prêt / en recharge, doublons, t_run, jauge, portrait, confiance, bornes, passage d'une vidéo, branchement PC."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pytest

pytest.importorskip("numpy")
from PIL import Image

import rotation as R

CFG = dict(R.charger_config(), detection="luminance", planche=False)   # les tests de luminance restent ; l'OCR a ses tests ci-dessous
Z = {"skill_1": [0.70, 0.80, 0.78, 0.95], "skill_2": [0.80, 0.80, 0.88, 0.95], "ultimate": [0.90, 0.60, 0.98, 0.75],
     "sjw_skill_1": [0.05, 0.80, 0.12, 0.95], "core": [0.45, 0.02, 0.55, 0.05], "portrait": [0.02, 0.30, 0.10, 0.50], "qte": [0.4, 0.4, 0.6, 0.5]}
HUNTER_DB = {"hunters": {"h1": {"skills": [{"type": "skill_1", "cooldown": 8.0}, {"type": "skill_2", "cooldown": 16.0}, {"type": "ultimate", "cooldown": 45.0}]}},
             "sjw_skills": {"double-slash": {"cooldown": 10.0}}}


def image(boutons=None, jauge=0.0, portrait=120, qte=0, taille=(640, 360)):
    """Image synthétique 16:9 : fond noir, boutons de luminance donnée, jauge (part remplie), portrait uni."""
    im = Image.new("L", taille, 0)
    w, h = taille
    for nom, lum in (boutons or {}).items():
        x0, y0, x1, y1 = Z[nom]
        im.paste(lum, (round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    x0, y0, x1, y1 = Z["core"]
    im.paste(255, (round(x0 * w), round(y0 * h), round(x0 * w + jauge * (x1 - x0) * w), round(y1 * h)))
    x0, y0, x1, y1 = Z["portrait"]
    im.paste(portrait, (round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    x0, y0, x1, y1 = Z["qte"]
    im.paste(qte, (round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    return im.convert("RGB")


def serie(f, duree=6.0, fps=10):
    return [(round(i / fps, 3), f(i / fps)) for i in range(int(duree * fps))]


# --- boutons prêt / en recharge ----------------------------------------------------------------------------------------------

def test_bouton_pret_puis_en_recharge_date_a_la_premiere_image_en_recharge():
    s = [(t, 60.0 if 1.0 <= t < 3.0 or 4.0 <= t < 5.5 else 200.0) for t, _ in serie(lambda t: 0)]
    assert R.transitions_recharge(R.etats_bouton(s, CFG)) == [1.0, 4.0]


def test_une_image_sombre_isolee_n_est_pas_une_utilisation():
    s = [(t, 60.0 if abs(t - 2.0) < 1e-6 else 200.0) for t, _ in serie(lambda t: 0)]
    assert R.transitions_recharge(R.etats_bouton(s, CFG)) == []


def test_bouton_qui_ne_varie_pas_n_est_jamais_releve():
    assert R.transitions_recharge(R.etats_bouton([(t, 200.0) for t, _ in serie(lambda t: 0)], CFG)) == []
    assert R.transitions_recharge(R.etats_bouton([], CFG)) == []


def test_luminance_et_remplissage_sur_images_synthetiques():
    assert R.luminance(image({"skill_1": 200}), Z["skill_1"]) == 200 and R.luminance(image({"skill_1": 60}), Z["skill_1"]) == 60
    assert R.remplissage(image(jauge=1.0), Z["core"]) > 0.95 and R.remplissage(image(jauge=0.0), Z["core"]) < 0.05


# --- doublons, t_run -------------------------------------------------------------------------------------------------------

def test_deux_detections_a_moins_de_0_5_s_sont_un_seul_evenement():
    e = lambda t, slot="skill_1": {"t": t, "slot": slot, "hunter": "h1"}
    assert [x["t"] for x in R.fusionner_doublons([e(2.0), e(2.3), e(2.0, "skill_2"), e(3.0)])] == [2.0, 2.0, 3.0]
    assert [x["t"] for x in R.fusionner_doublons([e(2.0), e(2.5)])] == [2.0, 2.5]          # 0,5 s exactement : deux événements


def test_t_run_et_duree():
    run = R.construire_run(1, 4.0, 23.9, [{"t": 6.5, "hunter": "sjw", "slot": "sjw_skill_1", "source": "hud-recharge", "confidence": "sur"},
                                          {"t": 9.0, "hunter": "h1", "slot": "tag", "trigger": "qte", "source": "portrait"}], ["bornes-incertaines"])
    assert (run["run_start_t"], run["run_end_t"], run["duration_s"]) == (4.0, 23.9, 19.9)
    assert [(e["t"], e["t_run"], e["trigger"]) for e in run["events"]] == [(6.5, 2.5, None), (9.0, 5.0, "qte")]
    assert run["events"][0]["skill_id"] is None and run["limites"] == ["bornes-incertaines"]


# --- relevé d'une run -----------------------------------------------------------------------------------------------------

def _frames():
    def f(t):
        return image({"skill_1": 60 if 1.0 <= t < 3.0 else 200, "skill_2": 200, "sjw_skill_1": 60 if 2.0 <= t < 4.0 else 200},
                     jauge=1.0 if t < 3.5 else 0.0, portrait=120 if t < 3.0 else 40)
    return serie(f)


def test_releve_complet_sur_images_synthetiques():
    ev, lim = R.releves_run(_frames(), Z, CFG, HUNTER_DB, skills_sjw={"sjw_skill_1": "double-slash"})
    par = {(e["slot"], e["hunter"]): e for e in ev}
    assert ("skill_1", "inconnu") in par and par[("skill_1", "inconnu")]["t"] == 1.0           # aucun chasseur identifié sans carte de référence
    assert par[("sjw_skill_1", "sjw")]["t"] == 2.0 and par[("sjw_skill_1", "sjw")]["skill_id"] == "double-slash"
    assert any(e["slot"] == "tag" and e["t"] == 3.0 and e["trigger"] == "inconnu" for e in ev)
    assert any(e["slot"] == "core" and e["t"] == 3.5 for e in ev)
    assert "chasseurs-inconnus" in lim
    assert not any(e["slot"] == "skill_2" for e in ev)


def test_bannière_qte_donne_trigger_qte():
    def f(t):
        return image({"skill_1": 200}, portrait=120 if t < 3.0 else 40, qte=200 if t >= 3.0 else 0)
    ev, _ = R.releves_run(serie(f), Z, CFG, HUNTER_DB)
    assert [e["trigger"] for e in ev if e["slot"] == "tag"] == ["qte"]


def test_cooldown_read_et_ocr():
    assert R.lire_recharge("7.3") == 7.3 and R.lire_recharge("12") == 12.0 and R.lire_recharge("x") is None
    ev, _ = R.releves_run(_frames(), Z, CFG, HUNTER_DB, ocr=lambda im: "8.2")
    assert next(e for e in ev if e["slot"] == "skill_1")["cooldown_read"] == 8.2


# --- confiance ----------------------------------------------------------------------------------------------------------------

def _e(t, lu=None, hunter="h1", slot="skill_1", skill_id=None):
    return {"t": t, "hunter": hunter, "slot": slot, "skill_id": skill_id, "cooldown_read": lu, "source": "hud-recharge"}


def test_confiance_par_la_recharge_de_la_base():
    ev = R.evaluer_confiance([_e(1, 8.4), _e(20, 12.0), _e(40, None), _e(41.0, None, hunter="inconnu")], HUNTER_DB)
    assert [e["confidence"] for e in ev] == ["sur", "a_verifier", "sur", "a_verifier"]


def test_recharge_relancee_trop_tot_est_a_verifier():
    ev = R.evaluer_confiance([_e(1.0), _e(5.0)], HUNTER_DB)                 # recharge 8 s : 2e utilisation à 4 s d'écart
    assert [e["confidence"] for e in ev] == ["sur", "a_verifier"]
    ev = R.evaluer_confiance([_e(1.0), _e(8.5)], HUNTER_DB)                  # 7,5 s ≥ 8 − 1 : respectée
    assert ev[1]["confidence"] == "sur"


def test_sjw_confiance_par_skill_id_et_base_absente():
    ev = R.evaluer_confiance([_e(1, 10.5, hunter="sjw", slot="sjw_skill_1", skill_id="double-slash"), _e(2, 3.0, hunter="sjw", slot="sjw_qte")], HUNTER_DB)
    assert [e["confidence"] for e in ev] == ["sur", "a_verifier"]


def test_v6_lectures_reelles_wj9():
    # extraits de `_crops/wJ9CwjKwyco_ocr.json` (PC, 17/11) : chiffre de tête perdu (« 4 » pour 15), trous dans une suite constante (E « 14 »)
    N = None
    f = [(2.0, N), (2.5, 15), (3.0, 4), (3.5, N), (4.0, 1), (4.5, 13), (5.0, 12), (15.5, 2), (16.0, "hors"), (23.5, 7), (24.5, 7), (25.5, 0.5), (26.5, 1)]
    assert R.transitions_chiffres(f) == [(2.5, 15)]          # médiane (4) avant v6 ; 7 à 23,5 = recharge entamée, pas un lancement
    e = [(27.5, 14), (28.0, N), (28.5, 14), (29.0, 14), (29.5, N), (30.0, 14), (30.5, 14)]
    assert R.transitions_chiffres(e) == []                   # même chiffre 5 fois : icône
    assert R.transitions_chiffres([(0.0, N), (0.5, N), (1.0, 14), (1.5, 14), (2.0, 13), (2.5, 13)]) == [(1.0, 14)]


def test_v7_ralenti_et_recharge_de_chasseur_plausible():
    # a-923ClD9Rc 75-84 s : ralenti 0,5x, 4 lectures par chiffre (14, 13, 12) : un vrai compte à rebours
    f = [(74.5, None)] + [(75.0 + 0.5 * i, 14 - i // 4) for i in range(12)]
    assert R.transitions_chiffres(f) == [(75.0, 14)]
    # 5 lectures identiques ou plus = icône
    assert R.transitions_chiffres([(0.0, None), (0.5, None)] + [(1.0 + 0.5 * i, 14) for i in range(5)]) == []


# --- critères d'acceptation BOT ------------------------------------------------------------------------------------------------

def test_controles_bot():
    ev = [{"t": 6.0, "hunter": "sjw", "slot": "sjw_skill_1", "source": "hud-recharge", "confidence": "sur", "t_game": 2.0},
          {"t": 7.0, "hunter": "h1", "slot": "skill_1", "source": "hud-recharge", "confidence": "sur", "t_game": 3.0},
          {"t": 9.0, "hunter": "h1", "slot": "tag", "source": "portrait", "trigger": "inconnu", "t_game": 5.0}]
    run = R.construire_run(1, 4.0, 23.9, ev, [])
    assert run["events"][0]["t_game"] == 2.0 and list(run["events"][0]).index("t_game") == list(run["events"][0]).index("cooldown_read") + 1
    f = R.fichier({"video_id": "v", "week": "w", "mode": "bot"}, [run])
    c = {n: ok for n, ok, _ in R.controles_bot(f, 19.926, 38.0, (9.281, 14.986, 19.926), HUNTER_DB)}
    assert all(v is True for v in c.values()), c
    # durée 3× le chrono : pas un échec (limite bornes-incertaines ailleurs) ; composition 0 = non évaluable ; chasseur inconnu = non évaluable
    c = {n: ok for n, ok, _ in R.controles_bot(f, 5.0, 0, (), HUNTER_DB)}
    assert c["durée ≥ chrono − 0,5 s"] is True and c["fin avant la composition"] is None
    c = {n: ok for n, ok, _ in R.controles_bot(f, 25.0, 20.0, (9.281, 30.0), HUNTER_DB)}
    assert c["durée ≥ chrono − 0,5 s"] is False and c["fin avant la composition"] is False
    inconnu = R.construire_run(1, 0.0, 30.0, [{"t": 1.0, "hunter": "inconnu", "slot": "tag", "source": "portrait"}], [])
    c = {n: ok for n, ok, _ in R.controles_bot(R.fichier({"video_id": "v", "week": "w", "mode": "bot"}, [inconnu]), 19.9)}
    assert c["≥ 1 événement par chasseur actif identifié"] is None and c["t_game croissant, ≤ chrono, phases dans la fenêtre"] is None
    # t_game : décroissant, ou dernier > chrono = échec
    for tg in ([5.0, 3.0], [1.0, 21.0]):
        e2 = [{"t": 1.0 + i, "hunter": "sjw", "slot": "sjw_skill_1", "source": "x", "t_game": v} for i, v in enumerate(tg)]
        c = {n: ok for n, ok, _ in R.controles_bot(R.fichier({"video_id": "v", "week": "w", "mode": "bot"}, [R.construire_run(1, 0.0, 30.0, e2, [])]), 19.9)}
        assert c["t_game croissant, ≤ chrono, phases dans la fenêtre"] is False
    assert R.controles_bot({"runs": [R.construire_run(1, None, None, [], ["hud-non-trouve"])]})[0][1] is None


def test_lire_chrono_et_t_game():
    assert R.lire_chrono("00:12.345") == 12.345 and R.lire_chrono("12.3") is None and R.lire_chrono("1:05.5") == 65.5
    assert R.lire_chrono("19.926") == 19.926 and R.lire_chrono("") is None and R.lire_chrono("abc") is None
    from PIL import Image
    crops = {1.0: Image.new("RGB", (4, 4)), 2.0: Image.new("RGB", (4, 4), "white")}
    lectures = {id(crops[1.0]): "00:03.500", id(crops[2.0]): "bruit"}
    ev = [{"t": 1.1, "slot": "skill_1"}, {"t": 2.0, "slot": "skill_2"}, {"t": 9.0, "slot": "ultimate"}]
    R.ajouter_t_game(ev, crops, lambda im: lectures[id(im)])
    assert [e["t_game"] for e in ev] == [3.5, None, None]       # illisible ou hors tolérance : null
    assert [e["t_game"] for e in R.ajouter_t_game([{"t": 1.0}], {}, None)] == [None]


def test_ocr_chrono_vote_entre_seuils():
    class O:
        def __init__(self, textes): self.textes = list(textes)
        def ocr(self, png, **kw): return self.textes.pop(0)
    from PIL import Image
    im = Image.new("RGB", (80, 20), "black")
    with tempfile.TemporaryDirectory() as tmp:
        assert R.lire_chrono(R.ocr_chrono(O(["06:06780", "00:06.760", "00:06.760"]), tmp)(im)) == 6.76     # seuil 170 faux, 190 et 210 d'accord
        assert R.ocr_chrono(O(["00:06.760", "00:07.100", ""]), tmp)(im) == ""                              # deux lectures différentes : jamais deviné
        assert R.lire_chrono(R.ocr_chrono(O(["01:05.500"] * 3), tmp)(im)) == 65.5


def test_debut_derniere_run_coupure_longue():
    # a-923ClD9Rc : HUD 12,5-29, 35-43, 56,5-88, 88,5-104 → la run = dernier groupe (coupure 43-56,5 > 10 s)
    pres = {t / 2: (12.5 <= t / 2 < 29 or 35 <= t / 2 < 43 or 56.5 <= t / 2 < 104) for t in range(0, 220)}
    assert R.debut_derniere_run(pres, 104.0) == 56.5
    # wJ9CwjKwyco : HUD 0-17 puis 23-31,5 (cinématique de 6 s) → une seule run depuis 0
    pres = {t / 2: (t / 2 < 17 or 23 <= t / 2 < 31.5) for t in range(0, 74)}
    assert R.debut_derniere_run(pres, 37.0) == 0.0
    assert R.debut_derniere_run({}, 10.0) is None


def test_temps_sans_hud():
    pres = {t / 2: not (16.5 <= t / 2 < 24 or t / 2 >= 31.5) for t in range(0, 74)}
    sh = R.temps_sans_hud(pres, 0.0, 37.0, 0.5)
    assert sh == 13.0 and R.construire_run(1, 0.0, 37.0, [], [], sh)["sans_hud_s"] == 13.0
    assert R.temps_sans_hud({}, 0, 10, 0.5) is None and "sans_hud_s" not in R.construire_run(1, 0, 1, [], [])


# --- passage d'une vidéo (faux outils : images synthétiques) ---------------------------------------------------------------------

class Outils:
    def __init__(self, f, taille=(640, 360)):
        self.f, self.taille, self.appels = f, taille, []

    def images(self, chemin, segments, dossier, prefixe="f", hauteur=None):
        sortie = []
        for k, (debut, duree, pas) in enumerate(segments):
            self.appels.append((debut, duree, pas, hauteur))
            n = int(round(duree / pas))
            for i in range(n):
                t = round(debut + i * pas, 3)
                p = Path(dossier) / f"{prefixe}{k}_{i:05d}.png"
                self.f(t, self.taille).save(p)
                sortie.append((t, p))
        return sortie


def _ctx(**kw):
    return {"video_id": "wJ9CwjKwyco", "week": "2026-11-12", "mode": "bot", "gate": None, "run_id": "bot-2026-11-12-wJ9CwjKwyco", "ligne": {},
            "t_result": 12.0, "chrono_s": 8.0, "t_composition": 30.0, "phases": [3.0, 6.0], **kw}


def _hud(t, taille):
    return image({"skill_1": 60 if 4.0 <= t < 6.0 else 200, "sjw_skill_1": 60 if 6.0 <= t < 8.0 else 200} if t >= 2.0 else {}, portrait=120, taille=taille)


def test_passage_video_ecrit_le_fichier_de_la_spec(tmp_path):
    cfg = {**CFG, "zones": Z, "fps": 10, "scan_pas_s": 0.5}
    o = Outils(_hud)
    with tempfile.TemporaryDirectory() as tmp:
        etat = R.passage_video(o, "v.mp4", _ctx(), cfg, HUNTER_DB, tmp, racine=tmp_path)
    assert etat == "fait" and o.appels[0][3] == 720 and o.appels[1][2] == pytest.approx(0.1)             # balayage puis 10 images/s en 720p
    d = json.loads((tmp_path / "data/rotations/2026-11-12/bot/wJ9CwjKwyco.json").read_text(encoding="utf-8"))
    assert set(d) == {"spec", "video_id", "week", "mode", "gate", "run_id", "runs"} and d["spec"] == 1
    r = d["runs"][0]
    assert (r["run_start_t"], r["run_end_t"]) == (2.0, 12.0) and r["duration_s"] == 10.0
    assert [(e["slot"], e["t"], e["t_run"]) for e in r["events"] if e["slot"] != "tag"] == [("skill_1", 4.0, 2.0), ("sjw_skill_1", 6.0, 4.0)]
    rap = (tmp_path / "data/rotations/2026-11-12/_rapport.md").read_text(encoding="utf-8")
    assert "bot · wJ9CwjKwyco · run 1" in rap and "OK : durée ≥ chrono − 0,5 s" in rap and "NON ÉVALUABLE : t_game" in rap


def test_hud_non_calibre_limite_et_recadrages_de_calibration(tmp_path):
    with tempfile.TemporaryDirectory() as tmp:
        non_calibre = dict(CFG, zones={k: None for k in CFG["zones"]})                                  # la config réelle est calibrée (v2)
        etat = R.passage_video(Outils(_hud), "v.mp4", _ctx(), non_calibre, HUNTER_DB, tmp, racine=tmp_path)
    assert etat == "absent"
    r = json.loads((tmp_path / "data/rotations/2026-11-12/bot/wJ9CwjKwyco.json").read_text(encoding="utf-8"))["runs"][0]
    assert r["limites"] == ["hud-non-trouve"] and r["events"] == []
    crops = list((tmp_path / "data/rotations/2026-11-12/bot/_crops").glob("*.jpg"))
    assert crops and all(Image.open(c).size[0] <= 960 for c in crops)                                      # jamais l'image entière


def test_format_non_16_9(tmp_path):
    with tempfile.TemporaryDirectory() as tmp:
        etat = R.passage_video(Outils(_hud, (640, 480)), "v.mp4", _ctx(), {**CFG, "zones": Z}, HUNTER_DB, tmp, racine=tmp_path)
    assert etat == "absent"
    d = json.loads((tmp_path / "data/rotations/2026-11-12/bot/wJ9CwjKwyco.json").read_text(encoding="utf-8"))
    assert d["runs"][0]["limites"] == ["format"] and d["runs"][0]["events"] == []


def test_bornes_incertaines_sans_results_lu(tmp_path):
    with tempfile.TemporaryDirectory() as tmp:
        R.passage_video(Outils(lambda t, tl: _hud(t, tl) if t < 9.0 else image(taille=tl)), "v.mp4", _ctx(t_result=None), {**CFG, "zones": Z}, HUNTER_DB, tmp,
                        racine=tmp_path, duree_s=14)
    r = json.loads((tmp_path / "data/rotations/2026-11-12/bot/wJ9CwjKwyco.json").read_text(encoding="utf-8"))["runs"][0]
    assert "bornes-incertaines" in r["limites"] and r["run_end_t"] is not None


# --- sélection et branchement PC -------------------------------------------------------------------------------------------------

def _racine_bot_provisoire(tmp):
    """Copie de data/runs de la semaine avec le BOT sans ligne classée (cas testé ; le vrai classement en a une depuis le 19/11)."""
    import shutil
    src = R.RACINE / "data" / "runs" / "2026-11-12"
    dst = Path(tmp) / "data" / "runs" / "2026-11-12"
    shutil.copytree(src, dst)
    bot = json.loads((dst / "bot.json").read_text(encoding="utf-8"))
    for r in bot:
        r["rank"] = None
    (dst / "bot.json").write_text(json.dumps(bot), encoding="utf-8")
    return Path(tmp)


def test_selection_top3_bot_et_etat_pc_rotation(tmp_path):
    sem, rac = "2026-11-12", _racine_bot_provisoire(tmp_path)
    CFG0 = {**CFG, "videos_calibration": [], "modes": ["bot"]}        # ce test suit le BOT seul ; les autres modes ont leurs tests plus bas
    cal = R.a_traiter(sem, {}, racine=rac, cfg={**CFG, "modes": ["bot"], "videos_calibration": ["wJ9CwjKwyco", "a-923ClD9Rc"]})   # le mécanisme reste : vidéos hors top 3 relevées
    assert {"wJ9CwjKwyco", "a-923ClD9Rc"} <= set(cal) and "videos_calibration" not in CFG
    top = R.a_traiter(sem, {}, racine=rac, cfg=CFG0)            # l'ordre suit bot.json (change à chaque classement) : pas de ids figés
    assert len(top) == 3 and len(set(top)) == 3
    fait = {top[2]: {"pc": {"rotation": "fait", "rotation_version": CFG["version"]}}, top[0]: {"pc": {"rotation": "erreur", "rotation_version": CFG["version"]}}}
    assert R.a_traiter(sem, fait, racine=rac, cfg=CFG0) == [top[1]]
    ancienne = {top[2]: {"pc": {"rotation": "absent", "rotation_version": 0}}}                          # version de la calibration augmentée : refait
    assert top[2] in R.a_traiter(sem, ancienne, racine=rac, cfg=CFG0)
    assert R.a_traiter(sem, {}, racine=rac, cfg={**CFG0, "budget_par_mode": 2}) == top[:2]
    assert R.a_traiter(sem, {}, racine=rac, cfg={**CFG, "modes": ["poc"], "top": 3}) != []              # un autre mode se branche par la configuration


def test_traiter_images_appelle_apres_sur_la_video_deja_telechargee():
    import pc
    from test_tri34 import OutilsImages
    config = pc.charger_config()
    o = OutilsImages({})
    vu = []
    etat = {"tri3": "fait", "tri4": "fait"}
    pc.traiter_images("wJ9CwjKwyco", {"duration": "PT49S", "mode_guess": ["bot"], "lang": "en"}, o, config, [], etat, "2026-11-17",
                      apres=lambda chemin, tmp: vu.append((Path(chemin).name, Path(tmp).exists())))
    assert vu == [("wJ9CwjKwyco", True)] and [a for a in o.appels if a[0] == "dl"] == [("dl", "wJ9CwjKwyco")]          # un seul téléchargement
    assert not any(a[0] == "img" for a in o.appels)                                                         # tris déjà faits : aucune image relue


# --- POC, GB, HOTM (v2.1) ----------------------------------------------------------------------------------------------------

def _racine_modes(tmp_path):
    d = tmp_path / "data" / "runs" / "2026-11-12"
    d.mkdir(parents=True)
    def ligne(mode, vid, rang, gate=None, videos=None, ts=None):
        videos = videos or [vid]
        return {"run_id": f"{mode}-2026-11-12-{vid}", "mode": mode, "video_id": vid, "rank": rang, "confidence": "sur", "gate": gate,
                "score": {"total": 10, "runs": [10], "unit": "points"},
                "runs_detail": [{"video_id": v, "t": (ts or [None] * 9)[i]} for i, v in enumerate(videos)]}
    fichiers = {"bot": [ligne("bot", f"b{i}", i) for i in range(1, 5)],
                "poc": [ligne("poc", f"p{i}", i) for i in range(1, 5)],
                "gb": [ligne("gb", "g1", 1, videos=["g1", "g1b"]), ligne("gb", "g2", 2), ligne("gb", "g3", 3), ligne("gb", "g4", 4)],
                "hotm-gate-1": [ligne("hotm", f"h1{i}", i, gate=1) for i in range(1, 5)],
                "hotm-gate-2": [ligne("hotm", f"h2{i}", i, gate=2) for i in range(1, 3)]}
    for nom, lignes in fichiers.items():
        (d / f"{nom}.json").write_text(json.dumps(lignes), encoding="utf-8")
    return tmp_path


def test_selection_top3_de_chaque_mode_et_de_chaque_porte(tmp_path):
    racine = _racine_modes(tmp_path)
    cfg = dict(R.charger_config(), modes=["bot", "poc", "gb"], videos_calibration=[])
    sel = R.selection("2026-11-12", racine, cfg)
    assert [m for m, _ in sel] == ["bot"] * 3 + ["poc"] * 3 + ["gb"] * 3          # BOT d'abord ; HOTM arrêté (v11)
    assert not any(m == "hotm" for m, _ in sel)


def test_a_traiter_toutes_les_videos_de_la_ligne_et_budget_par_groupe(tmp_path):
    racine = _racine_modes(tmp_path)
    cfg = dict(R.charger_config(), modes=["bot", "poc", "gb"], videos_calibration=[], budget_par_mode=2)
    sortie = R.a_traiter("2026-11-12", {}, racine, cfg)
    assert sortie == ["b1", "b2", "p1", "p2", "g1", "g1b", "g2"]       # 2 lignes par groupe ; g1 = 2 vidéos
    fait = {"g1": {"pc": {"rotation": "fait", "rotation_version": cfg["version"]}}}
    assert "g1" not in R.a_traiter("2026-11-12", fait, racine, cfg) and "g1b" in R.a_traiter("2026-11-12", fait, racine, cfg)


def test_contexte_run_de_la_video_dans_la_ligne(tmp_path):
    racine = _racine_modes(tmp_path)
    cfg = dict(R.charger_config(), modes=["bot", "poc", "gb"], videos_calibration=[])
    c = R.contexte("2026-11-12", "g1b", racine, cfg)
    assert c["mode"] == "gb" and [r["run_index"] for r in c["runs_video"]] == [2] and c["chrono_s"] is None
    assert R.contexte("2026-11-12", "h21", racine, cfg) is None and R.contexte("2026-11-12", "inconnue", racine, cfg) is None


def test_deux_runs_dans_une_meme_video_deux_entrees_runs(tmp_path):
    def hud2(t, taille):
        if t < 2.0 or 12.0 <= t < 14.0:
            return image(taille=taille)                                              # écran sans HUD (avant la run 1, Results 1 puis chargement)
        return _hud(t if t < 12.0 else t - 12.0, taille)
    ctx = _ctx(mode="poc", t_result=12.0, chrono_s=None, runs_video=[{"run_index": 2, "t_result": 26.0}, {"run_index": 1, "t_result": 12.0}])
    cfg = {**CFG, "zones": Z, "fps": 10, "scan_pas_s": 0.5}
    with tempfile.TemporaryDirectory() as tmp:
        etat = R.passage_video(Outils(hud2), "v.mp4", ctx, cfg, HUNTER_DB, tmp, racine=tmp_path)
    assert etat == "fait"
    d = json.loads((tmp_path / "data/rotations/2026-11-12/poc/wJ9CwjKwyco.json").read_text(encoding="utf-8"))
    r1, r2 = d["runs"]
    assert (r1["run_index"], r1["run_start_t"], r1["run_end_t"]) == (1, 2.0, 12.0)
    assert (r2["run_index"], r2["run_start_t"], r2["run_end_t"]) == (2, 14.0, 26.0)              # la 2e run commence après le Results de la 1re
    assert [e["t"] for e in r2["events"] if e["slot"] == "skill_1"] == [16.0] and [e["t"] for e in r1["events"] if e["slot"] == "skill_1"] == [4.0]


def test_par_mode_reduit_fps_et_ecart_duree_max(tmp_path):
    cfg = {**CFG, "zones": Z, "fps": 10, "scan_pas_s": 0.5, "par_mode": {"gb": {"fps": 2, "duree_max_s": 420}}}
    o = Outils(_hud)
    with tempfile.TemporaryDirectory() as tmp:
        R.passage_video(o, "v.mp4", _ctx(mode="gb", chrono_s=None), cfg, HUNTER_DB, tmp, racine=tmp_path)
    assert o.appels[1][2] == pytest.approx(0.5)                                                      # 2 images/s en GB (mémoire), 10 au BOT


# --- v2.1 : non-régression sur a-923ClD9Rc (lectures et événements réels du passage PC du 18/11) -----------------------------

A923 = Path(__file__).resolve().parents[2] / "data" / "rotations" / "2026-11-12" / "bot"


def _lectures_a923(bouton):
    ocr = json.loads((A923 / "_crops" / "a-923ClD9Rc_ocr.json").read_text(encoding="utf-8"))
    hud = ocr["hud"]
    return [(t, "hors" if not hud.get(str(t), True) else (v if (v := R.lire_recharge(x)) is not None and 0 <= v <= 99 else None)) for t, x in ocr["brut"][bouton]]


@pytest.mark.skipif(not (A923 / "_crops" / "a-923ClD9Rc_ocr.json").exists(), reason="lectures réelles de a-923ClD9Rc absentes du dépôt")
def test_v21_a923_ultime_une_seule_recharge_deja_en_cours():
    lect = _lectures_a923("sjw_ultimate")
    assert [t for t, _ in R.transitions_chiffres(lect)] != []                                                    # avant v2.1 : 2 faux lancements
    entamees = []
    assert R.transitions_chiffres(lect, base_a=lambda t: 60, compte=entamees) == []                              # ultime SJW : base 60 s
    assert entamees == [81.5]                                                                                    # 1 recharge entamée comptée ; le « 36 » = suite de la recharge


def test_v21_premiere_lecture_sous_0_6_de_la_base_et_base_inconnue():
    lect = [(0.0, None), (0.5, None), (1.0, 8), (1.5, 8), (2.0, 7), (2.5, 7)]
    assert R.transitions_chiffres(lect, base_a=lambda t: 60) == [] and R.transitions_chiffres(lect, base_a=lambda t: None) == [(1.0, 8)]      # base inconnue : règle précédente
    assert R.transitions_chiffres([(0.0, None), (0.5, None), (1.0, 60), (1.5, 60), (2.0, 59), (2.5, 59)], base_a=lambda t: 60) == [(1.0, 60)]


def test_v21_fin_de_run_au_chrono_final_et_tag_min_s():
    cfg = {"t_game_tolerance_s": 0.5, "tag_min_s": 4.0}
    ev = lambda t, tg, slot="tag": {"t": t, "t_game": tg, "slot": slot}
    liste = [ev(88.4, 15.925), ev(89.3, 15.925), ev(92.9, 17.38), ev(96.9, 19.37), ev(97.9, 19.558), ev(100.3, 19.558), ev(101.0, 19.558, "sjw_skill_1")]
    sortie, t_fin = R.appliquer_v21(liste, 19.558, cfg)
    assert t_fin == 97.9 and [e["t"] for e in sortie] == [88.4, 92.9, 96.9]                          # le 101,0 sort de la run ; les tag à moins de 4 s aussi
    assert R.appliquer_v21(liste, 25.0, cfg)[1] is None                                              # dernier t_game ≠ chrono : règle précédente
    assert R.appliquer_v21([ev(1.0, None), ev(2.0, None)], 19.558, cfg)[1] is None and R.appliquer_v21([], 19.558, cfg) == ([], None)


@pytest.mark.skipif(not (A923 / "a-923ClD9Rc.json").exists(), reason="relevé réel de a-923ClD9Rc absent du dépôt")
def test_v21_a923_evenements_reels_non_regression():
    d = json.loads((A923 / "a-923ClD9Rc.json").read_text(encoding="utf-8"))["runs"][0]
    sortie, t_fin = R.appliquer_v21(d["events"], 19.558, R.charger_config())
    assert t_fin in (None, 97.9)                                                                      # 97,9 s sur l'ancien relevé ; None si le relevé est déjà coupé (v2.2)
    assert not [e for e in sortie if e["slot"] == "sjw_ultimate" and 13.0 < (e["t_game"] or 0) < 16.0]  # pas de faux ultime du « 36 »
    tags = [e["t"] for e in sortie if e["slot"] == "tag"]
    assert all(b - a >= 4.0 for a, b in zip(tags, tags[1:]))                                          # aucun couple de tag à moins de 4 s
    assert all(e["t_game"] is None or e["t_game"] < 19.558 or e["t"] == t_fin for e in sortie)       # rien après t_game 19.558 sauf le premier qui l'atteint
    assert t_fin is None or not [e for e in sortie if e["t"] > t_fin]


def test_v21_portrait_masque_ignore_le_chiffre_de_recharge():
    np = pytest.importorskip("numpy")
    zone = [0.0, 0.0, 1.0, 1.0]
    base = Image.new("RGB", (64, 64), (90, 90, 90))
    avec_chiffre = base.copy()
    avec_chiffre.paste((255, 255, 255), (22, 22, 42, 42))                                              # chiffre de recharge au centre
    cfg = {"portrait_diff": 25, "fusion_s": 0.5}
    v = lambda im: R.vignette(im, zone, masque=[0.25, 0.25, 0.75, 0.75])
    assert R.changements_portrait([(0.0, R.vignette(base, zone)), (0.5, R.vignette(avec_chiffre, zone))], dict(cfg, portrait_diff=5)) == [0.5]     # sans masque : faux changement
    assert R.changements_portrait([(0.0, v(base)), (0.5, v(avec_chiffre))], dict(cfg, portrait_diff=5)) == []                                   # masqué : aucun
    autre = Image.new("RGB", (64, 64), (230, 230, 230))
    assert R.changements_portrait([(0.0, v(base)), (0.5, v(autre))], cfg) == [0.5]                                                                # un vrai changement reste vu


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))


def test_ocr_recharge_lit_un_chiffre_avec_le_vrai_tesseract(tmp_path):
    import shutil
    import subprocess
    if not shutil.which("tesseract"):
        import pytest
        pytest.skip("tesseract absent")
    from PIL import Image, ImageDraw, ImageFont

    class Outils:
        def ocr(self, png, langues=None, psm=6, timeout=120, extra=None):
            return subprocess.run(["tesseract", str(png), "stdout", "-l", langues, "--psm", str(psm), *(extra or [])],
                                  capture_output=True, text=True, timeout=timeout).stdout

    for texte, attendu in (("5", 5.0), ("9", 9.0), ("12", 12.0), ("60", 60.0)):                       # bouton de 46 x 50 px, chiffre blanc au centre (HUD 720p)
        im = Image.new("RGB", (46, 50), (60, 70, 80))
        ImageDraw.Draw(im).text((23, 25), texte, fill=(255, 255, 255), font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16), anchor="mm")
        lu = R.ocr_recharge(Outils(), tmp_path)(im)
        assert R.lire_recharge(lu) == attendu, (texte, lu)
    assert not list(tmp_path.glob("_recharge_*.png"))


def test_ocr_recharge_ne_leve_jamais(tmp_path):
    from PIL import Image

    class Casse:
        def ocr(self, *a, **k):
            raise RuntimeError("tesseract")
    assert R.ocr_recharge(Casse(), tmp_path)(Image.new("RGB", (10, 10))) == ""


def test_planche_zones_ecrit_planche_et_series(tmp_path):
    imgs = {t: Image.new("RGB", (1280, 720), (40 + int(t) * 10,) * 3) for t in (0.0, 0.5, 1.0)}
    cfg = dict(CFG, planche=True)
    f = R.planche_zones(_ctx(), imgs, {"skill_1": [0.8, 0.8, 0.9, 0.9]}, cfg, racine=tmp_path)
    assert f.exists() and Image.open(f).size == (46 * 3, 14 + 50)
    s = json.loads((f.parent / "wJ9CwjKwyco_series.json").read_text(encoding="utf-8"))
    assert s["lignes"] == ["skill_1"] and len(s["luminance"]["skill_1"]) == 3
    assert R.planche_zones(_ctx(), imgs, {"skill_1": [0.8, 0.8, 0.9, 0.9]}, dict(CFG, planche=False), racine=tmp_path) is None


def test_hud_present_separe_hud_et_cinematique():
    import numpy as np
    rng = np.random.default_rng(1)
    icone = rng.random((16, 16)) * 200
    vig = [(0.0, icone), (0.5, icone + 3), (1.0, rng.random((16, 16)) * 200), (1.5, icone + 1), (2.0, icone)]
    assert R.hud_present(vig) == {0.0: True, 0.5: True, 1.0: False, 1.5: True, 2.0: True}


def test_etats_par_chiffres_ignore_hors_hud_et_pont_un_chiffre_manque():
    lect = [(0.0, None), (0.5, 15), (1.0, 15), (1.5, None), (2.0, 14), (2.5, "hors"), (3.0, "hors"), (3.5, None), (4.0, None), (4.5, None)]
    etats = R.etats_par_chiffres(lect)
    assert [e for _, e in etats] == ["pret", "recharge", "recharge", "recharge", "recharge", "pret", "pret", "pret"]
    assert [t for t, _ in etats][:5] == [0.0, 0.5, 1.0, 1.5, 2.0]


def test_transitions_chiffres_lance_avec_valeur_et_ignore_recharge_initiale():
    deja = [(0.0, 9), (0.5, 8), (1.0, None), (1.5, None), (2.0, 15), (2.5, 15), (3.0, 14), (3.5, 14)]
    assert R.transitions_chiffres(deja) == [(2.0, 15)]                     # le chiffre 9 de la 1re image : lancement inconnu, aucun événement
    assert R.transitions_chiffres([(0.0, 5), (0.5, 4), (1.0, 3)]) == []
    assert R.transitions_chiffres([]) == []


def test_releves_run_par_chiffres_pas_de_bruit_de_luminance():
    zones = {"skill_1": [0.0, 0.0, 0.1, 0.1], "ancre": [0.9, 0.9, 1.0, 1.0]}
    cfg = dict(CFG, detection="ocr", ocr_pas_s=0.5)
    frames = []
    for k in range(40):                                                        # 4 s à 10 images/s ; la luminance du bouton saute sans raison
        im = Image.new("RGB", (160, 90), (30, 30, 30))
        im.paste((255, 255, 255), (150, 82, 160, 90))
        im.paste(((k * 37) % 255,) * 3, (0, 0, 16, 9))
        frames.append((k / 10, im))
    lectures = iter([""] * 2 + ["15", "15", "14", "14", "13", "13"])
    ev, lim = R.releves_run(frames, zones, cfg, ocr=lambda im: next(lectures, "12"))
    lancers = [(e["slot"], e["t"], e["cooldown_read"]) for e in ev if e["slot"] == "skill_1"]
    assert lancers == [("skill_1", 1.0, 15.0)]


def test_purger_constantes_et_mediane_des_premieres_lectures():
    icone = [(k / 2, 4) for k in range(12)]                                    # icône lue « 4 » pendant 6 s : pas un compte à rebours
    assert all(v is None for _, v in R.purger_constantes(icone))
    assert R.purger_constantes([(0.0, 15), (0.5, 15), (1.0, 14)]) == [(0.0, 15), (0.5, 15), (1.0, 14)]
    lect = [(0.0, None), (0.5, None), (1.0, 4), (1.5, 14), (2.0, 14), (2.5, 13), (3.0, 13)]       # 1re lecture « 4 » pour 14
    assert R.transitions_chiffres(lect) == [(1.0, 14)]
    assert R.transitions_chiffres(icone + [(7.0, None), (7.5, None), (8.0, 9), (8.5, 9), (9.0, 8)]) == [(8.0, 9)]


def test_chiffres_manques_ne_font_pas_un_nouveau_lancement():
    lect = [(0.0, None), (0.5, None), (1.0, 14), (1.5, 14), (2.0, 13), (2.5, None), (3.0, None), (3.5, None), (4.0, None),
            (4.5, 10), (5.0, 10), (5.5, 9), (6.0, 9)]                           # 13 -> 10 : le compteur continue, aucun nouveau lancement
    assert R.transitions_chiffres(lect) == [(1.0, 14)]
    relance = lect[:5] + [(2.5 + k / 2, None) for k in range(1, 20)] + [(14.0, 14), (14.5, 14), (15.0, 13)]       # 10 s plus tard : nouveau lancement
    assert R.transitions_chiffres(relance) == [(1.0, 14), (14.0, 14)]
    hors = lect[:5] + [(2.5 + k / 2, "hors") for k in range(1, 40)] + [(22.5, 13), (23.0, 13), (23.5, 12)]       # cinématique : le chrono ne court pas
    assert R.transitions_chiffres(hors) == [(1.0, 14)]


def test_v22_marge_de_2_s_avant_un_nouveau_lancement():
    lect = [(0.0, 10)] + [(0.5 * i, None) for i in range(1, 20)]
    assert R._suite_de_recharge(lect, 7.5, 10, base=60) is True          # 7,5 s < 0 + 10 − 2 : pas un lancement
    assert R._suite_de_recharge(lect, 8.5, 10, base=60) is False         # ≥ 8 s : lancement possible (réduction de recharge)
    assert R._suite_de_recharge(lect, 7.5, 10, base=60, marge_s=0.0) is True and R._suite_de_recharge(lect, 9.0, 10, base=60, marge_s=0.0) is True
    assert R._suite_de_recharge(lect, 7.5, 10, base=None) is False       # base inconnue : règle précédente


def test_v22_un_recadrage_du_portrait_par_video(tmp_path):
    frames = [(float(i), Image.new("RGB", (1920, 1080), (i * 10, 0, 0))) for i in range(10)]
    ctx = {"week": "2026-11-12", "mode": "bot", "video_id": "VID"}
    f = R.diagnostic_portrait(ctx, frames, [0.1, 0.1, 0.3, 0.3], [{"slot": "tag", "t": 3.0}], {}, racine=tmp_path)
    assert f == tmp_path / "data/rotations/2026-11-12/bot/_crops/VID_portrait.jpg" and f.exists()
    with Image.open(f) as im:
        assert max(im.size) <= 480
    assert R.diagnostic_portrait(ctx, frames, [0.1, 0.1, 0.3, 0.3], [], {}, racine=tmp_path) == f       # un seul par vidéo
    assert R.diagnostic_portrait(ctx, [], [0.1, 0.1, 0.3, 0.3], [], {}, racine=tmp_path) is None


def test_chrono_fiable_ignore_le_score_a_verifier_debut_fin():
    ok = {"confidence": "sur", "score_source": "video-complete", "score": {"total": 19.5}}
    assert R.chrono_fiable(ok) == 19.5
    assert R.chrono_fiable({**ok, "confidence": "a_verifier", "score_source": "debut-fin", "score": {"total": 14.515}}) is None
    assert R.chrono_fiable({**ok, "confidence": "a_verifier"}) == 19.5       # a_verifier d'une autre source (guide, miniature) : gardé


# --- v12 : mesure des animations ----------------------------------------------------------------------------------------

ZA = {k: Z[k] for k in ("skill_1", "skill_2", "ultimate", "sjw_skill_1")}


def _frames_animation(appui=2.0, fin_anim=3.2):
    """skill_1 pressé à `appui` (passe en recharge), les autres boutons prêts s'assombrissent jusqu'à `fin_anim`."""
    def f(t):
        autres = 90 if appui + 0.1 <= t < fin_anim else 200
        return image({"skill_1": 60 if t >= appui else 200, "skill_2": autres, "ultimate": autres, "sjw_skill_1": autres})
    return serie(f, 6.0)


def test_v12_animation_mesuree():
    ev = [{"t": 2.5, "slot": "skill_1", "hunter": "h1"}]       # instant relevé au pas OCR de 0,5 s
    n = R.mesurer_animations(_frames_animation(), ZA, ev, CFG)
    assert n == 1
    assert ev[0]["t_appui"] == 2.0
    assert abs(ev[0]["anim_s"] - 1.2) < 0.051 and abs(ev[0]["anim_fin"] - 3.2) < 0.051


def test_v12_sans_baisse_pas_de_duree():
    frames = serie(lambda t: image({"skill_1": 60 if t >= 2.0 else 200, "skill_2": 200, "ultimate": 200}), 6.0)
    ev = [{"t": 2.0, "slot": "skill_1", "hunter": "h1"}, {"t": 1.0, "slot": "tag", "hunter": "h1"}]
    assert R.mesurer_animations(frames, ZA, ev, CFG) == 0
    assert "anim_s" not in ev[0] and ev[0]["t_appui"] == 2.0 and "t_appui" not in ev[1]


def test_v12_ecriture_et_version(tmp_path):
    ctx = {"week": "2026-11-12", "mode": "bot", "video_id": "VID"}
    ev = [{"t": 2.5, "slot": "skill_1", "hunter": "h1"}]
    frames = _frames_animation()
    R.mesurer_animations(frames, ZA, ev, CFG)
    assert not R.animations_a_jour("2026-11-12", "bot", "VID", CFG, tmp_path)
    assert R.ecrire_animations(ctx, 1, ev, R.series_fines(frames, ZA), CFG, tmp_path) == 1
    assert R.animations_a_jour("2026-11-12", "bot", "VID", CFG, tmp_path)
    doc = json.loads((tmp_path / "data/rotations/2026-11-12/_animations_bot.json").read_text())
    assert doc["VID"]["confidence"] == "a_verifier" and doc["VID"]["runs"]["1"][0]["anim_s"] == ev[0]["anim_s"]
    fines = json.loads((tmp_path / "data/rotations/2026-11-12/bot/_crops/VID_fine_run1.json").read_text())
    assert len(fines["t"]) == 60 and set(fines["luminance"]) == set(ZA)
    cfg2 = dict(CFG, mesure_animation=dict(CFG["mesure_animation"], version=2))
    assert not R.animations_a_jour("2026-11-12", "bot", "VID", cfg2, tmp_path)


def test_v12_config_refaire_vide_et_bot_mesure():
    cfg = R.charger_config()
    assert cfg["refaire"]["videos"] == []          # 03/12 : on repart de la semaine 2026-12-03 (passage normal)
    assert cfg["mesure_animation"]["actif"] and "bot" in cfg["mesure_animation"]["modes"]


def test_v12_rattrapage_pc(monkeypatch, tmp_path):
    import pc
    appels, faits = [], set()
    cfg = dict(CFG, refaire={"videos": [{"semaine": "2026-11-12", "mode": "bot", "video_id": v} for v in ("A", "B", "C")]})
    monkeypatch.setattr(pc.rotation, "animations_a_jour", lambda s, m, v, c, r: v in faits or v == "A")

    def passage(vid, sem, outils, chemin, tmp, meta, d, journal):
        appels.append((vid, sem))
        faits.add(vid)
        return "fait"
    monkeypatch.setattr(pc, "passage_rotation", passage)

    class O:
        def telecharger(self, vid, tmp):
            if vid == "C":
                raise RuntimeError("HTTP Error 429: Too Many Requests")
            return Path(tmp) / f"{vid}.mp4"

    class D:
        def videos(self, sem):
            return {}
    n, rep = pc.rattrapage_rotation(D(), O(), lambda m: None, cfg=cfg)
    assert (n, rep) == (1, True) and appels == [("B", "2026-11-12")]
    n, rep = pc.rattrapage_rotation(D(), O(), lambda m: None, horloge=lambda: 10, fin=5, cfg=cfg)
    assert (n, rep) == (0, False)        # budget dépassé : rien
