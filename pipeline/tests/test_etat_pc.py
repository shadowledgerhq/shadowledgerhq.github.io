import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import etat_pc


def test_ecartees_sans_mode_affichees():
    n = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data/pcs").mkdir(parents=True)
        (Path(tmp) / "data/pcs/pc-boulot.json").write_text(json.dumps({"passage": "2026-12-05T13:00:03+00:00", "traitees": 5, "ecartees_sans_mode": 6, "alertes": []}))
        etat_pc.RACINE = Path(tmp)
        t = etat_pc.construire(n, {"pc-perso": {"role": "principal", "vu": n - 60}}, {}, horaires={})
    assert "lues 5 ; écartées sans téléchargement 6" in t


def test_verdict_et_erreurs():
    n = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data/pcs").mkdir(parents=True)
        (Path(tmp) / "data/pcs/pc-lycee.json").write_text(json.dumps({"passage": "2026-12-05T10:00:00+00:00", "traitees": 3, "alertes": ["yt-dlp introuvable", "ras"]}))
        etat_pc.RACINE = Path(tmp)
        t = etat_pc.construire(n, {"pc-perso": {"role": "principal", "vu": n - 60}}, {}, horaires={})
    assert "À corriger" in t and "yt-dlp : yt-dlp introuvable" in t and "pc perso (principal)" in t
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    ok = etat_pc.construire(n, {k: {"role": r, "vu": n - 60} for k, _, r in etat_pc.PCS}, {}, horaires={})
    assert "Tout va bien" in ok


def _ts(j, h, m=0):
    from datetime import datetime
    from semaine import PARIS
    return datetime(2026, 12, j, h, m, tzinfo=PARIS).timestamp()


def _vus(**kw):
    return {f"pc-{k}": {"role": "principal" if k == "perso" else "renfort", "vu": v} for k, v in kw.items()}


def test_perso_entre_deux_passages_n_est_pas_muet():
    """05/12 : pc perso à 08h00, il est 15h23 : le passage de 16h n'est pas encore attendu -> pas d'alerte (l'ancien seuil de 3 h l'accusait à tort)."""
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    t = etat_pc.construire(_ts(5, 15, 23), _vus(perso=_ts(5, 8), lycee=_ts(5, 15, 23), boulot=_ts(5, 14)), {})
    assert "Tout va bien" in t and "Prochain passage attendu : 05/12 16:00" in t


def test_perso_muet_apres_passage_manque():
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    t = etat_pc.construire(_ts(5, 17, 5), _vus(perso=_ts(5, 8), lycee=_ts(5, 17), boulot=_ts(5, 16)), {})
    assert "À corriger" in t and "pc perso muet : passage de 16:00 manqué" in t and "dernier signe 05/12 08:00 (Paris)" in t
    assert "0_demarrer.bat" in t and "4_journal.bat" in t


def test_renfort_alerte_apres_deux_passages_manques_seulement():
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    un = etat_pc.construire(_ts(5, 17, 5), _vus(perso=_ts(5, 16), lycee=_ts(5, 15), boulot=_ts(5, 14)), {})     # boulot : 16h manqué seulement
    deux = etat_pc.construire(_ts(5, 19, 5), _vus(perso=_ts(5, 16), lycee=_ts(5, 17), boulot=_ts(5, 14)), {})   # boulot : 16h et 18h manqués
    assert "Tout va bien" in un and "pc boulot muet" in deux


def test_sans_reseau_aucune_alerte_muet():
    etat_pc.RACINE = Path(tempfile.mkdtemp())
    assert "Tout va bien" in etat_pc.construire(_ts(5, 17, 5), {}, {}, muets=False)


def test_comptes_et_raison_zero():
    ligne = etat_pc.comptes({"traitees": 0, "file_vue": 0, "raison_zero": "file vide (aucune vidéo à lire)"})
    assert ligne == "Vidéos : file vue au départ 0 ; lues 0 — rien lu : file vide (aucune vidéo à lire)"
    import pc_rapport
    assert pc_rapport.raison_zero({"file": 3, "verrouillees": 3}, 0, 0, False) == "3 vidéo(s) déjà prises par un autre PC"
    assert pc_rapport.raison_zero({"file": 3, "anti_bot": 1}, 0, 0, True).startswith("YouTube")
    assert pc_rapport.raison_zero({"file": 3}, 2, 0, False) is None


def test_horaires_coherents_avec_les_scripts_windows():
    """Le JSON des horaires attendus doit refléter les tâches réellement installées (installer_taches.ps1 / installer_reseau.ps1)."""
    import re
    import pc_horaires
    cfg = pc_horaires.charger()
    ps = (Path(__file__).resolve().parents[1] / "pc" / "installer_taches.ps1").read_text(encoding="utf-8")
    heures_ps = set(re.findall(r"-At (\d\d:\d\d)", ps))
    assert heures_ps == {"08:00", "16:00", "00:00", "22:00", "01:00"}
    tous = {h for j in pc_horaires.JOURS for h in pc_horaires.heures_du_jour(cfg["pc-perso"], __import__("datetime").date(2026, 12, 7 + pc_horaires.JOURS.index(j)))}
    assert tous == heures_ps
    rs = (Path(__file__).resolve().parents[1] / "pc" / "installer_reseau.ps1").read_text(encoding="utf-8")
    assert '$heure = "09:00"; $pas = 2; $duree = 14' in rs and 'if ($nom -eq "pc-boulot") { $heure = "08:00" }' in rs
    assert pc_horaires.heures_du_jour(cfg["pc-boulot"], __import__("datetime").date(2026, 12, 5)) == [f"{h:02d}:00" for h in range(8, 23, 2)]
    assert pc_horaires.heures_du_jour(cfg["pc-lycee"], __import__("datetime").date(2026, 12, 5)) == [f"{h:02d}:00" for h in range(9, 24, 2)]
    jeu = pc_horaires.heures_du_jour(cfg["pc-perso"], __import__("datetime").date(2026, 12, 10))
    mer = pc_horaires.heures_du_jour(cfg["pc-perso"], __import__("datetime").date(2026, 12, 9))
    assert jeu == ["01:00", "08:00", "16:00"] and mer == ["00:00", "08:00", "16:00", "22:00"]


def test_scripts_bat_sans_perte_de_fichiers_locaux():
    """0_demarrer.bat / lancer_pc.bat / 1_mettre_a_jour.bat passent par mettre_a_jour_code.bat (stash + pull + remise), jamais « git checkout -- data »."""
    racine = Path(__file__).resolve().parents[2]
    for f in ("outils-pc/0_demarrer.bat", "pipeline/pc/lancer_pc.bat", "outils-pc/1_mettre_a_jour.bat"):
        t = (racine / f).read_text(encoding="utf-8")
        assert "mettre_a_jour_code.bat" in t and "checkout -- data" not in t, f
    aide = (racine / "pipeline/pc/mettre_a_jour_code.bat").read_text(encoding="utf-8")
    assert "git stash push --include-untracked" in aide and "git stash pop" in aide and "git pull --rebase origin main" in aide
    d = (racine / "outils-pc/0_demarrer.bat").read_text(encoding="utf-8")
    assert "Dossier du depot utilise : %CD%" in d and 'cd /d "%~dp0.."' in d
    assert b"\r\n" in (racine / "outils-pc/0_demarrer.bat").read_bytes()


def test_part_d_un_autre_pc_n_est_pas_une_incoherence():
    import pc

    class D:
        def processed(self):
            return {"v": {"week": "s", "status": "en_cours", "pc_needed": True}}
    assert pc.diag_file(D(), "s", {"file": 0, "autre_pc": 1})[2] is None
    assert pc.diag_file(D(), "s", {"file": 0})[2].startswith("INCOHÉRENT")
