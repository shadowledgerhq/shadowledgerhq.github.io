"""06/12 (G800ZYLetno es, dBlrS78-zmA ru, pc-boulot) : vidéos GB filmées avec le client du jeu en espagnol et en russe, finies en
« libellés inconnus (aucun écran GB reconnu) » alors que l'écran Results y figure. Libellés es/ru en configuration, OCR `rus`,
langue sans libellés signalée « non supportée », zones recalées sur un jeu filmé avec bandes noires (G800ZYLetno, JypGHz1DBZg).
Textes : OCR réels des images de diagnostic (docs/essais/ocr, 06/12)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bandes_noires
import elements_hud
import ocr_ecrans
import pc
import pc_lecture
from donnees import charger_config

CONFIG = charger_config()

ES_RESULTS = ("sResultado ee ere\n‘Dargo, cuerno del mar azul\nPt\nLJ\n= Gs sortc0sa , Recompensa de ira\nf i ( “Y 51) 7\n"
              "| 1/7 Pulsa aqui para continuar.\nOZ. \"\n4 BONES ¥, jNuevo récord!\nSAR yi, - = ‘\nAN; aa 31,503,862196,817 185 vy\n")
ES_RESULTS_SUCC = ("Pac It>ac - ‘ © Tiempode progreso 03:00\nJo, cuerno del mar azul , ‘\nPuntuaci6n del jugador\n°\n"
                   "Puntuaci6én de sucesor a . *\nRango de cazador ‘ . M4 mn ‘\n" "BN ‘ Reintentar Salir\n")
ES_HUD = "DEB manual 3K MANUAL es on 100100% x2297) ' © 02:54 Il I\" puntos 25,042,059,056 ; ee E Po Gd Conteo de ira del jefe x30 é BI"
RU_RESULTS = (", | льтат © Время прогресса 03:00\nДарг ‚Р ого моря .\nСчет игрока < .\n‘ §,009,813,618,301 @) eS\n\\ | +\n"
              "=a наследника - 3 г р я 2\nК И aS 5)...\nранг охотника а / № ‹\nas ” Новый рекорд! _ 7 ae >”\n"
              "CPR Cmais Итоговый счет © cers состояния рости ® \\ р\n© ва ооо 7356960 ПВА 997 №\nПовторить Выход\n")
RU_HUD = ("МВ змлкт Хх ВРУЧНУЮ $s ВРУЧНУЮ ———_—_—_—= SSS ыы о x106058 © 2 ll\nОчки 10,114,632,433,447 . Bt} SH CV & Gee\n"
          "Сотни состояний x140 С CIC) 1% '\n‘ Команда А.\n20.73")


def test_results_espagnol_reconnu_avec_ligne_successeur():
    assert ocr_ecrans.langue_results(ES_RESULTS, CONFIG) == "es"
    assert ocr_ecrans.detecter(ES_RESULTS, CONFIG) == "gb_results_partiel"
    assert ocr_ecrans.mise_en_page_results(ES_RESULTS_SUCC, CONFIG) == "successeur"


def test_hud_espagnol_points_et_compteur():
    assert ocr_ecrans.langue_hud(ES_HUD, CONFIG) == "es"
    h = ocr_ecrans.lire_gb_combat(ES_HUD, CONFIG)
    assert h["points"] == 25042059056 and h["rage_count"] == 30 and h["chrono"] == 174


def test_results_russe_reconnu_avec_ligne_successeur():
    assert ocr_ecrans.langue_results(RU_RESULTS, CONFIG) == "ru"
    assert ocr_ecrans.detecter(RU_RESULTS, CONFIG) == "gb_results_partiel"
    assert ocr_ecrans.mise_en_page_results(RU_RESULTS, CONFIG) == "successeur"      # « Счет наследника » lu « =a наследника »


def test_hud_russe():
    assert ocr_ecrans.langue_hud(RU_HUD, CONFIG) == "ru"
    h = ocr_ecrans.lire_gb_combat(RU_HUD, CONFIG)
    assert h["points"] == 10114632433447 and h["rage_count"] == 140


def test_portugais_pas_pris_pour_espagnol():
    pt = "Resultado\nPontuação do Jogador\nRank do Caçador\nPontuação Final\nNúmero de Fúrias\nTempo de Progresso"
    assert ocr_ecrans.langue_results(pt, CONFIG) == "pt"


def test_boss_dargo_en_espagnol_et_russe():
    assert ocr_ecrans.boss_connu("Dargo, cuerno del mar azul", CONFIG) == "Dargo, cuerno del mar azul"
    assert ocr_ecrans.boss_connu("Дарго, Рог лазурного моря", CONFIG) == "Дарго, Рог лазурного моря"


def test_langue_video_et_ocr_russe():
    cfg = CONFIG["pc"]["images"]
    assert pc_lecture.langue_video({"lang": "es-419"}) == "es"
    assert pc_lecture.langue_video({"lang": None, "title": "Guild Boss (F2P) 601 Дней"}) == "ru"
    assert pc_lecture.langue_video({"lang": "en", "title": "601 Дней"}) == "en"            # langue déclarée prioritaire
    assert pc_lecture.langue_video({"lang": "und", "title": "길드 보스"}) == "ko"
    assert pc_lecture.langue_video({"title": "Guild Boss"}) is None
    assert pc_lecture.langues_ocr({"mode_guess": ["gb"], "lang": "ru"}, cfg) == "eng+rus"
    assert pc_lecture.langues_ocr({"mode_guess": ["gb"], "lang": "es"}, cfg) == "eng"       # espagnol : alphabet latin, eng suffit


class _Executer:
    def __init__(self):
        self.cmds = []

    def __call__(self, cmd, **kw):
        self.cmds.append(cmd)
        return type("R", (), {"returncode": 0, "stdout": "texte", "stderr": ""})()


def test_langue_ocr_absente_retiree_de_tesseract(monkeypatch):
    ex = _Executer()
    o = pc.Outils(CONFIG["pc"], executer=ex)
    monkeypatch.setattr(o, "langues_installees", lambda: {"eng", "kor", "jpn"})
    assert o.langues_absentes("eng+rus") == ["rus"]
    o.ocr("x.png", "eng+rus")
    assert ex.cmds[-1][ex.cmds[-1].index("-l") + 1] == "eng"
    monkeypatch.setattr(o, "langues_installees", lambda: None)          # liste inconnue : rien n'est retiré
    o.ocr("x.png", "eng+rus")
    assert ex.cmds[-1][ex.cmds[-1].index("-l") + 1] == "eng+rus"


def _image(bandes=0.05, fond=(60, 40, 90)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1920, 1080), fond)
    d = ImageDraw.Draw(im)
    if bandes:
        h = int(1080 * bandes)
        d.rectangle([0, 0, 1919, h - 1], fill=(0, 0, 0))
        d.rectangle([0, 1080 - h, 1919, 1079], fill=(0, 0, 0))
        d.rectangle([0, 900, 400, 1079], fill=(200, 50, 30))          # avatar du streamer qui déborde sur la bande du bas
    return im


def test_bandes_noires_detectees():
    c = bandes_noires.cadre_utile(_image(0.05))
    assert c and c[0] == 0.0 and c[2] == 1.0 and abs(c[1] - 0.05) < 0.01 and abs(c[3] - 0.9) < 0.02
    assert bandes_noires.cadre_utile(_image(0)) is None                       # image pleine
    assert bandes_noires.cadre_utile(_image(0, (0, 0, 0))) is None            # transition toute noire
    assert bandes_noires.cadre_utile(_image(0.3)) is None                     # cadre utile < 60 % : jamais recalé
    assert bandes_noires.cadre_utile("introuvable.png") is None


def test_bandes_noires_gauche_droite_ignorees():
    from PIL import ImageDraw
    im = _image(0)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 60, 1079], fill=(0, 0, 0))
    d.rectangle([1859, 0, 1919, 1079], fill=(0, 0, 0))
    assert bandes_noires.cadre_utile(im) is None          # bords sombres d'un écran plein (vignette) : jamais une preuve


def test_recaler_bords_et_centre():
    cadre = (0.0, 0.05, 1.0, 0.9)
    assert bandes_noires.recaler([0.15, 0.247, 0.115, 0.045], None) == [0.15, 0.247, 0.115, 0.045]
    x, y, l, h = bandes_noires.recaler([0.15, 0.247, 0.115, 0.045], cadre, "joueur", "bords")      # colonne de gauche : contre le bord
    assert abs(x - (0.135 - bandes_noires.MARGE)) < 1e-3 and abs(y - (0.05 + 0.247 * 0.9)) < 1e-3 and abs(h - 0.0405) < 1e-3
    x, *_ = bandes_noires.recaler([0.93, 0.045, 0.07, 0.06], cadre, "temps", "bords")                # temps : contre le bord droit
    assert abs(x - (1 - 0.07 * 0.9 - bandes_noires.MARGE)) < 1e-3
    x, _, l, _ = bandes_noires.recaler([0.5, 0.86, 0.12, 0.085], cadre, "rage", "centre")           # compteur : sans marge
    assert x == 0.5 and abs(l - 0.108) < 1e-3


def test_element_jamais_lu_avec_bandes_noires():
    cfg = CONFIG.get("elements_hud") or {"zones": [[0.9, 0.3, 0.02, 0.03]]}
    assert elements_hud.lire_losanges(_image(0.05), cfg) == [None] * len(cfg["zones"])


class _OutilsZones:
    def __init__(self, image):
        self.image, self.vus = image, []

    def dimensions(self, png):
        return (1920, 1080)

    def recadrer(self, png, zone, echelle=3, seuil=None):
        self.vus.append(tuple(zone))
        return "z"

    def ocr(self, *a, **k):
        return ""


def test_zones_recalees_et_mise_en_page_transmise(monkeypatch, tmp_path):
    png = tmp_path / "r.png"
    _image(0.05).save(png)
    o = _OutilsZones(png)
    z = pc_lecture.lire_zones_results(o, png, CONFIG, "gb_results_partiel", ES_RESULTS_SUCC, "eng")
    assert z["_layout"] == "successeur" and z["_cadre"] and z["_mode_cadre"] in ("bords", "centre")
    assert tuple(CONFIG["gb"]["zones"]["joueur"]) not in o.vus                 # aucune zone lue à sa place d'origine
    png2 = tmp_path / "p.png"
    _image(0).save(png2)
    o2 = _OutilsZones(png2)
    z2 = pc_lecture.lire_zones_results(o2, png2, CONFIG, "gb_results", "Final Score Hunter Rank", "eng")
    assert "_cadre" not in z2 and z2["_layout"] == "standard" and tuple(CONFIG["gb"]["zones"]["joueur"]) in o2.vus


def test_note_bandes_noires_et_successeur_compte():
    ecran = {"notes_extra": []}
    zones = {"format_ok": True, "_layout": "successeur", "_cadre": [0, 0.05, 1, 0.9], "successeur": "640,416,115,592"}
    ocr_ecrans._appliquer_zones(ecran, zones, CONFIG)
    assert "bandes noires : zones recalées" in ecran["notes_extra"]
    assert ecran["successeur_present"] and ecran["successor_score"] == 640416115592


@pytest.mark.parametrize("lang,attendu", [("es", "langue es gérée"), ("de", "langue de non supportée")])
def test_message_langue_geree_ou_non_supportee(monkeypatch, tmp_path, lang, attendu):
    from test_tri34 import OutilsImages, meta
    monkeypatch.setattr(pc, "RACINE", tmp_path)
    monkeypatch.setattr(pc_lecture, "RACINE", tmp_path)
    video = {**meta("v", ("gb",), "Guild Boss"), "duration": "PT4M29S", "lang": lang}
    etat = {"tri2": "fait", "results_lus": [], "fin_dense": True, "tri3": "a_faire", "tri4": "a_faire"}
    _, msg, _ = pc.traiter_images("v", video, OutilsImages({"v": {}}), CONFIG, [], etat, "2026-12-06")
    assert attendu in msg and "aucun écran GB reconnu" in msg and etat["libelles_inconnus"] == lang


RU_RESULTS_RAPIDE = ("© время прогресса 03:00\n\nат\n\n——\n\nго моря\n\n'Счет игрока\n\nG\n\nНаграда ярости\n\nСчет nan\n\nae\n\nРанг охотн\n")


def test_filtre_rapide_laisse_passer_le_results_russe():
    """dBlrS78-zmA (06/12, 03h) : au tri 4, l'écran Results russe (t=230 s) était écarté par le filtre rapide (marqueurs en/ko
    seulement) : aucune recherche du Results, vidéo restée « aucun écran GB reconnu »."""
    assert pc_lecture.ressemble_ecran(RU_RESULTS_RAPIDE)
    assert pc_lecture.ressemble_ecran(RU_RESULTS) and pc_lecture.ressemble_ecran(ES_RESULTS)


def test_relecture_manuelle_refait_fin_dense_et_balayage():
    import relectures
    p = {"v": {"week": "2026-12-03", "status": "en_cours", "pc": {"fin_dense": True, "balayage": True, "results_vides": [[0, 9]], "tri3": "fait", "tri4": "fait"}}}
    cfg = {"relectures_manuelles": {"version": 9, "videos": [{"id": "v", "semaine": "2026-12-03", "tris": [3, 4]}]}}
    relectures.poser_manuelles(None, "2026-12-03", cfg, p, "2026-12-06")
    assert not {"fin_dense", "balayage", "results_vides"} & set(p["v"]["pc"]) and p["v"]["pc"]["tri4"] == "a_faire"
