"""Verrou par vidéo entre PC (pc_reseau.py) : vrai dépôt git « distant » local, deux clones = deux PC."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pc_reseau


def g(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True,
                   env={**__import__("os").environ, **pc_reseau.ENV_GIT})


class Horloge:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


def monde():
    tmp = Path(tempfile.mkdtemp())
    g(tmp, "init", "--bare", "-b", "main", "origin.git")
    clones = []
    for n in ("a", "b"):
        g(tmp, "clone", "-q", "origin.git", n)
        clones.append(tmp / n)
    h = Horloge()
    perso = pc_reseau.Reseau(clones[0], "pc-perso", "principal", horloge=h)
    lycee = pc_reseau.Reseau(clones[1], "pc-lycee", "renfort", horloge=h)
    return perso, lycee, h


def test_un_seul_pc_prend_la_video():
    perso, lycee, _ = monde()
    assert perso.prendre("vid1") is True
    assert lycee.prendre("vid1") is False          # déjà pris : l'autre PC ne la lit pas
    assert lycee.prendre("vid2") is True           # une autre vidéo reste libre
    assert perso.prendre("vid1") is True           # reprise par son propriétaire (même passage relancé)


def test_course_simultanee_une_seule_gagnante():
    perso, lycee, _ = monde()
    perso.lire(), lycee.lire()                       # les deux ont vu « libre »
    sha_p = perso._commit({"pc": "pc-perso", "etat": "en_cours", "expire": 9e9})
    sha_l = lycee._commit({"pc": "pc-lycee", "etat": "en_cours", "expire": 9e9})
    ref = "refs/heads/verrou/course"
    c1 = perso._git("push", "--quiet", "origin", f"{sha_p}:{ref}")[0]
    c2 = lycee._git("push", "--quiet", "origin", f"{sha_l}:{ref}")[0]
    assert (c1 == 0) != (c2 == 0)          # exactement une gagnante


def test_verrou_perime_repris():
    perso, lycee, h = monde()
    assert perso.prendre("vid1")
    h.t += 91 * 60                                  # PC éteint : le verrou de 90 min est périmé
    assert lycee.prendre("vid1") is True
    assert perso.prendre("vid1") is False


def test_fait_garde_la_video_puis_expire():
    perso, lycee, h = monde()
    assert perso.prendre("vid1")
    assert perso.terminer("vid1")
    h.t += 3600
    assert lycee.prendre("vid1") is False          # faite il y a 1 h, données peut-être pas encore sur main
    h.t += 6 * 3600
    assert lycee.prendre("vid1") is True


def test_abandon_libere():
    perso, lycee, _ = monde()
    assert perso.prendre("vid1")
    assert perso.abandonner("vid1")
    assert lycee.prendre("vid1") is True


def test_reseau_coupe_ne_prend_rien():
    perso, _, _ = monde()
    perso.racine = Path(tempfile.mkdtemp())        # pas un dépôt git
    assert perso.prendre("vid1") is False


def test_battement_et_secours():
    perso, lycee, h = monde()
    lycee.lire()
    assert lycee.principal_silencieux()             # jamais vu : secours
    assert perso.battement()
    lycee.lire()
    assert not lycee.principal_silencieux()
    assert lycee.ordonner(["a", "b", "c"]) == ["c", "b", "a"]      # renfort : par la fin
    assert perso.ordonner(["a", "b", "c"]) == ["a", "b", "c"]
    h.t += 4 * 3600                                 # le principal se tait depuis 4 h
    lycee.lire()
    assert lycee.principal_silencieux()
    assert lycee.ordonner(["a", "b", "c"]) == ["a", "b", "c"]      # secours : ordre normal


def test_nettoyage():
    perso, _, h = monde()
    perso.prendre("vid1")
    perso.terminer("vid1")
    h.t += 100 * 3600
    perso.lire()
    assert perso.nettoyer() == 1
    perso.lire()
    assert "vid1" not in perso.verrous


def test_config_sans_nom_desactive():
    assert pc_reseau.depuis_config({}, ".") is None
    r = pc_reseau.depuis_config({"pc_nom": "PC Lycée", "pc_role": "renfort"}, ".")
    assert r.nom == "pc-lycée" and r.role == "renfort"


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("ok", nom)


def test_principal_faible_lit_seulement_en_secours():
    perso, lycee, h = monde()
    perso.lecture = "secours"
    lycee.battement()
    perso.lire()
    assert perso.renfort_actif() and not perso.peut_lire()       # un renfort vit : le perso laisse la lecture
    assert lycee.peut_lire()                                     # un renfort lit toujours
    h.t += 4 * 3600                                              # renfort muet depuis 4 h : secours
    perso.lire()
    assert not perso.renfort_actif() and perso.peut_lire()
    perso.lecture = "toujours"
    lycee.battement(); perso.lire()
    assert perso.peut_lire()                                     # sans réglage : comportement d'avant


def monde3():
    tmp = Path(tempfile.mkdtemp())
    g(tmp, "init", "--bare", "-b", "main", "origin.git")
    h = Horloge()
    pcs = {}
    for n, role, lecture in (("pc-perso", "principal", "secours"), ("pc-boulot", "renfort", "toujours"), ("pc-lycee", "renfort", "toujours")):
        g(tmp, "clone", "-q", "origin.git", n)
        pcs[n] = pc_reseau.Reseau(tmp / n, n, role, horloge=h, lecture=lecture)
    return pcs, h


def test_repartition_boulot_en_tete_lycee_en_queue():
    """05/12 : le boulot (16 Go) prend la tête de la file (candidates top 10), le lycée la fin ; le perso en secours ne pousse pas les renforts à la fin."""
    pcs, h = monde3()
    f = ["a", "b", "c"]
    pcs["pc-perso"].battement(); pcs["pc-boulot"].battement(); pcs["pc-lycee"].battement()
    for r in pcs.values():
        r.lire()
    assert pcs["pc-boulot"].ordonner(f) == ["a", "b", "c"]         # perso en secours : pas devant le boulot
    assert pcs["pc-lycee"].ordonner(f) == ["c", "b", "a"]          # boulot vivant : le lycée prend la fin
    h.t += 4 * 3600                                                # boulot éteint depuis 4 h
    pcs["pc-lycee"].battement(); pcs["pc-lycee"].lire()
    assert pcs["pc-lycee"].ordonner(f) == ["a", "b", "c"]          # secours : le lycée reprend la tête


def test_perso_actif_normal_devant_les_renforts():
    pcs, _ = monde3()
    pcs["pc-perso"].lecture = "toujours"                           # perso qui lit (réglage normal d'un PC puissant)
    pcs["pc-perso"].battement(); pcs["pc-boulot"].battement()
    pcs["pc-boulot"].lire()
    assert pcs["pc-boulot"].ordonner(["a", "b"]) == ["b", "a"]


def test_relecture_leve_le_verrou_fait():
    """05/12 : CKnyudAGR8w lue à 14h12 (verrou « fait » 6 h), relecture posée à 16h00 : les renforts ne pouvaient pas la reprendre avant 20h12."""
    perso, lycee, h = monde()
    assert lycee.prendre("vid1") and lycee.terminer("vid1")
    h.t += 3600
    assert lycee.prendre("vid1") is False          # bloquée par le verrou « fait »
    assert perso.liberer_fait("vid1") is True      # le principal pose la relecture : verrou levé
    assert lycee.prendre("vid1") is True           # relue tout de suite
    assert perso.liberer_fait("vid1") is False     # verrou « en_cours » (lecture en cours ailleurs) : laissé
    assert perso.prendre("vid1") is False
    assert perso.liberer_fait("absente") is False


# --- 06/12 : répartition par poids -----------------------------------------------------------------
REP = {"poids": {"pc-boulot": 55, "pc-perso": 30, "pc-lycee": 15}, "present_min": 60, "reprise_min": 90,
       "horaires": {"pc-perso": {"quotidien": ["08:00", "16:00", "00:00"]},
                    "pc-boulot": {"de": "08:00", "a": "22:00", "pas_h": 2},
                    "pc-lycee": {"de": "09:00", "a": "23:00", "pas_h": 2}}}


def _pc(nom, role="renfort", t=None):
    from datetime import datetime
    from semaine import PARIS
    h = Horloge()
    h.t = (t or datetime(2026, 12, 6, 14, 30, tzinfo=PARIS)).timestamp()
    r = pc_reseau.Reseau(".", nom, role, horloge=h, repartition=REP)
    return r, h


def test_proprietaire_stable_et_proche_des_poids():
    r, _ = _pc("pc-lycee")
    vids = [f"v{i:05d}" for i in range(3000)]
    parts = {}
    for v in vids:
        parts[r.proprietaire(v)] = parts.get(r.proprietaire(v), 0) + 1
    assert abs(parts["pc-boulot"] / 3000 - 0.55) < 0.04 and abs(parts["pc-perso"] / 3000 - 0.30) < 0.04
    autre, _ = _pc("pc-boulot")
    assert all(autre.proprietaire(v) == r.proprietaire(v) for v in vids[:200])     # même répartition sur tous les PC


def test_sa_part_puis_celle_des_absents():
    from datetime import datetime
    from semaine import PARIS
    # samedi 14h30 Paris : boulot vu il y a 10 min (présent), perso vu à 08h (absent : prochain passage 16h, dans 90 min pile -> présent)
    r, h = _pc("pc-lycee")
    r.pcs = {"pc-boulot": {"role": "renfort", "vu": h.t - 600}, "pc-perso": {"role": "principal", "vu": h.t - 6.5 * 3600}}
    vids = [f"v{i:03d}" for i in range(60)]
    ordre = r.ordonner(vids)
    assert all(r.proprietaire(v) == "pc-lycee" for v in ordre)                       # boulot présent, perso passe dans 90 min : rien à reprendre
    assert r.peut_lire()
    # 18h40 : perso absent (prochain 00h), boulot vu il y a 2 h (prochain 20h dans 80 min : présent)
    h.t = datetime(2026, 12, 6, 18, 40, tzinfo=PARIS).timestamp()
    r.pcs = {"pc-boulot": {"role": "renfort", "vu": h.t - 2400}, "pc-perso": {"role": "principal", "vu": h.t - 3 * 3600}}
    ordre = r.ordonner(vids)
    miens = [v for v in vids if r.proprietaire(v) == "pc-lycee"]
    perso = [v for v in vids if r.proprietaire(v) == "pc-perso"]
    assert ordre == miens + perso[::-1]
    # 23h40 : boulot absent jusqu'à 08h : le lycée reprend aussi sa part
    h.t = datetime(2026, 12, 6, 23, 40, tzinfo=PARIS).timestamp()
    r.pcs = {"pc-boulot": {"role": "renfort", "vu": h.t - 3 * 3600}, "pc-perso": {"role": "principal", "vu": h.t - (7 * 3600 + 40 * 60)}}
    assert set(r.ordonner(vids)) == set(vids) - set(perso)        # 00h perso dans 20 min : présent -> sa part reste


def test_perso_lit_sa_part_malgre_secours():
    r, h = _pc("pc-perso", "principal")
    r.lecture = "secours"
    r.pcs = {"pc-boulot": {"role": "renfort", "vu": h.t - 600}}
    assert r.peut_lire()
    assert r.ordonner(["a", "b", "c", "d", "e", "f"])     # au moins sa part, même avec un renfort vivant


def test_config_du_depot_charge_la_repartition():
    rep = pc_reseau.charger_repartition()
    assert rep and rep["poids"]["pc-boulot"] > rep["poids"]["pc-perso"] > rep["poids"]["pc-lycee"] > 0
    assert set(rep["horaires"]) == {"pc-perso", "pc-boulot", "pc-lycee"}


def test_pc_muet_apres_passage_manque_est_absent():
    """08/12 : lycée muet depuis 13h (passages de 15h et 17h manqués) : à 16h00 son prochain créneau (17h) est proche, mais il a déjà manqué 15h
    -> absent, ses vidéos sont lues par les autres. Un PC à l'heure (créneau pas encore dépassé) reste présent."""
    from datetime import datetime
    from semaine import PARIS
    r, h = _pc("pc-perso", "principal", datetime(2026, 12, 8, 16, 0, 30, tzinfo=PARIS))
    r.pcs = {"pc-lycee": {"role": "renfort", "vu": datetime(2026, 12, 8, 13, 0, 14, tzinfo=PARIS).timestamp()},
             "pc-boulot": {"role": "renfort", "vu": datetime(2026, 12, 8, 15, 30, tzinfo=PARIS).timestamp()}}
    assert not r.present("pc-lycee")
    assert r.present("pc-boulot")          # battement de 15h30 (moins de 60 min)
    vids = [f"v{i:03d}" for i in range(80)]
    lycee = [v for v in vids if r.proprietaire(v) == "pc-lycee"]
    assert lycee and set(lycee) <= set(r.ordonner(vids))        # le perso reprend la part du lycée muet
    r.pcs["pc-lycee"]["vu"] = datetime(2026, 12, 8, 15, 0, 5, tzinfo=PARIS).timestamp()
    assert r.present("pc-lycee")           # lycée venu à 15h : présent (prochain 17h)


def test_toute_la_file_garde_toutes_les_videos():
    """08/12 : --toute-la-file : le boulot lit aussi la part des PC présents (verrous par vidéo contre les doublons)."""
    r, h = _pc("pc-boulot")
    r.pcs = {"pc-perso": {"role": "principal", "vu": h.t - 600}, "pc-lycee": {"role": "renfort", "vu": h.t - 600}}
    vids = [f"v{i:03d}" for i in range(80)]
    assert len(r.ordonner(vids)) < 80      # sans le mode : la part des autres PC présents est laissée
    r.toute_la_file = True
    assert r.ordonner(vids) == vids


def test_antibot_regime_prudent_et_pause_doublee():
    """16/12 : un anti-bot met le réseau en régime prudent 24 h ; un 2e anti-bot dans ce délai double la pause (90 -> 180 min)."""
    perso, lycee, h = monde()
    assert perso.lire() and perso.regime_prudent() is None
    assert perso.prendre_youtube() is True
    perso.signaler_antibot()
    assert lycee.lire()
    assert lycee.regime_prudent() == {"max": 3, "espacement_s": 420}
    assert lycee.verrous["youtube"]["ab_n"] == 1 and lycee.etat_youtube()[0] == "antibot"
    h.t += 91 * 60                                    # pause de 90 min finie, régime prudent toujours actif
    assert lycee.lire() and lycee.etat_youtube() is None and lycee.regime_prudent()
    assert lycee.prendre_youtube() is True
    lycee.rendre_youtube()                            # la mémoire des anti-bot survit aux écritures du jeton
    assert perso.lire() and perso.verrous["youtube"]["ab_n"] == 1 and perso.etat_youtube()[0] == "pause"
    lycee.lire(); lycee.signaler_antibot()
    perso.lire()
    assert perso.verrous["youtube"]["ab_n"] == 2 and 170 * 60 <= perso.etat_youtube()[2] <= 180 * 60
    h.t += 25 * 3600                                  # plus d'anti-bot depuis 24 h : retour au plein régime
    perso.lire()
    assert perso.regime_prudent() is None
