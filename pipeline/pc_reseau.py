"""Plusieurs PC, un seul pipeline : verrou par vidéo et battement de cœur, via des branches git `verrou/…` (aucun fichier dans data/).

Principe : pousser une branche qui n'existe pas encore est ATOMIQUE sur GitHub (un seul PC y arrive). La branche
`verrou/<id_video>` est le verrou d'une vidéo ; son message (JSON) dit qui l'a pris, jusqu'à quand et dans quel état
(`en_cours` | `fait`). La branche `verrou/pc-<nom>` est le battement de cœur d'un PC (dernière heure vue). Ces branches ne
touchent ni `main` ni data/ : aucun conflit possible, et le workflow de fusion automatique (`claude/**` seulement) les ignore.

Rôles : `principal` (pc perso) traite la file dans l'ordre normal ; `renfort` (pc lycée, pc boulot) la prend par la FIN, sauf si le
principal n'a plus donné signe de vie depuis `silence_principal_h` heures : alors le renfort prend la file dans l'ordre normal (secours).
Sans réglage `pc_nom` dans pc_local.json, rien de tout cela n'est actif : le PC se comporte comme avant (un seul PC).

Réglages (pipeline/config/pc_local.json, propre à chaque PC) : {"pc_nom": "pc-perso", "pc_role": "principal"} ; facultatifs :
"verrou_min" (durée d'un verrou, défaut 90), "verrou_fait_h" (mémoire d'une vidéo faite non encore poussée, défaut 6), "silence_principal_h" (défaut 3).

Jeton YouTube (05/12, anti-bot) : les 3 PC utilisent le même compte YouTube (cookies Firefox d'Alexis), souvent la même adresse. La branche
`verrou/youtube` est un jeton unique : un seul PC à la fois appelle yt-dlp (téléchargement, -F, sous-titres), puis le jeton reste en « pause »
`espacement_youtube_s` secondes (défaut 240) pour tous, y compris le PC qui vient
d'appeler (26/12 : sans cela il enchaînait 5-6 téléchargements en 15 min et se faisait bloquer). Après un anti-bot, le PC bloqué pose `etat: antibot` pour `antibot_reseau_min` minutes
(défaut 90) : les autres PC n'appellent plus YouTube d'ici là (sans attendre que data/pc_pause_antibot.json arrive sur main). Un PC qui attend
le jeton plus de `attente_youtube_min` minutes (défaut 15) laisse ses vidéos restantes au passage suivant (rien n'est marqué)."""
import hashlib
import sous_processus  # noqa: F401  (décodage sûr des sorties d'outils, cf. sous_processus.py)
import json
import os
import subprocess
import time
from contextlib import contextmanager

PREFIXE = "verrou/"
PREFIXE_PC = "verrou/pc-"
ROLES = ("principal", "renfort")
PRIORITE = {"pc-perso": 0, "pc-boulot": 1, "pc-lycee": 2}     # 05/12 : rang de lecture (0 = en premier) : perso (RAM 4 Go) en secours passe derrière ; boulot (16 Go) devant lycée (2 cœurs, 4 Go)
JETON = "youtube"                    # verrou/youtube : jeton unique des appels yt-dlp (pas un identifiant de vidéo : 11 caractères)


class YoutubeOccupe(RuntimeError):
    """Le jeton YouTube n'a pas pu être pris (autre PC en cours, ou anti-bot signalé sur le réseau) : vidéo reportée, ni anti-bot ni erreur."""

ENV_GIT = {"GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true", "GIT_AUTHOR_NAME": "pipeline-sla", "GIT_AUTHOR_EMAIL": "pipeline@sla.invalid",
           "GIT_COMMITTER_NAME": "pipeline-sla", "GIT_COMMITTER_EMAIL": "pipeline@sla.invalid"}


def depuis_config(pc_cfg, racine, **kw):
    """Réseau actif seulement si `pc_nom` est défini (pc_local.json) ; sinon None (comportement d'un PC seul)."""
    nom = (pc_cfg or {}).get("pc_nom")
    if not nom:
        return None
    role = (pc_cfg or {}).get("pc_role", "principal")
    if role not in ROLES:
        raise ValueError(f"pc_role « {role} » inconnu (principal ou renfort)")
    return Reseau(racine, str(nom).strip().lower().replace(" ", "-"), role,
                  verrou_min=pc_cfg.get("verrou_min", 90), fait_h=pc_cfg.get("verrou_fait_h", 6),
                  silence_h=pc_cfg.get("silence_principal_h", 3), lecture=pc_cfg.get("pc_lecture", "toujours"),
                  espacement_s=pc_cfg.get("espacement_youtube_s", 240), attente_s=pc_cfg.get("attente_youtube_min", 15) * 60,
                  antibot_s=pc_cfg.get("antibot_reseau_min", 90) * 60, repartition=charger_repartition(),
                  prudent_s=pc_cfg.get("prudent_h", 24) * 3600, prudent_max=pc_cfg.get("prudent_max_videos", 3),
                  prudent_espacement_s=pc_cfg.get("prudent_espacement_s", 420), antibot_max_s=pc_cfg.get("antibot_reseau_max_min", 720) * 60, **kw)


def charger_repartition():
    """06/12 : bloc `repartition` de pipeline/config/pc_horaires.json (commun aux 3 PC), avec les horaires de passage ; None si absent ou illisible."""
    try:
        import pc_horaires
        cfg = pc_horaires.charger()
    except Exception:
        return None
    rep = cfg.get("repartition")
    if not rep or not any((rep.get("poids") or {}).values()):
        return None
    return {**rep, "horaires": {k: v for k, v in cfg.items() if k.startswith("pc-")}}


def _cle_pc(nom):
    return nom if nom.startswith("pc-") else f"pc-{nom}"


class Reseau:
    def __init__(self, racine, nom, role="principal", verrou_min=90, fait_h=6, silence_h=3, horloge=time.time, delai_s=60, lecture="toujours",
                 espacement_s=240, attente_s=900, antibot_s=5400, dormir=time.sleep, repartition=None,
                 prudent_s=86400, prudent_max=3, prudent_espacement_s=420, antibot_max_s=43200):
        self.racine, self.nom, self.role = racine, nom, role
        self.espacement_s, self.attente_s, self.antibot_s, self.dormir = espacement_s, attente_s, antibot_s, dormir
        # 16/12 (TVCe9v_Goko) : après un anti-bot, régime prudent (peu de vidéos par passage, appels espacés) et pause réseau qui double
        self.prudent_s, self.prudent_max, self.prudent_espacement_s, self.antibot_max_s = prudent_s, prudent_max, prudent_espacement_s, antibot_max_s
        self.jeton_tenu = 0          # profondeur d'imbrication du jeton YouTube (un appel yt-dlp dans un autre : un seul jeton)
        self.ttl, self.ttl_fait, self.silence = verrou_min * 60, fait_h * 3600, silence_h * 3600
        self.horloge, self.delai_s, self.lecture = horloge, delai_s, lecture
        self.verrous = {}            # id_video -> {"sha", "pc", "etat", "expire"} lus au dernier `lire()`
        self.pcs = {}                # nom -> {"role", "vu"}
        self.prises = set()
        self.repartition = repartition   # 06/12 : part de chaque PC (voir proprietaire / ordonner) ; None = ancien fonctionnement

    # --- git ----------------------------------------------------------------------------
    def _git(self, *args, entree=None):
        try:
            r = subprocess.run(["git", *args], cwd=self.racine, capture_output=True, text=True, encoding="utf-8", errors="replace", input=entree,
                               stdin=None if entree is not None else subprocess.DEVNULL, timeout=self.delai_s, env={**os.environ, **ENV_GIT})
        except subprocess.TimeoutExpired:
            return 124, "", "sans réponse (réseau ?)"
        return r.returncode, r.stdout or "", r.stderr or ""

    def _commit(self, donnees):
        """Commit sans fichier (arbre vide) dont le message est le JSON `donnees`. Retourne le sha ou None."""
        code, arbre, _ = self._git("mktree", entree="")
        if code:
            return None
        code, sha, _ = self._git("commit-tree", arbre.strip(), "-m", json.dumps(donnees, ensure_ascii=False, separators=(",", ":")))
        return sha.strip() if code == 0 else None

    def lire(self):
        """Charge tous les verrous et battements depuis GitHub. Retourne True si le réseau a répondu."""
        code, _, err = self._git("fetch", "--prune", "--quiet", "origin", "+refs/heads/verrou/*:refs/verrou/*")
        if code:
            return False
        code, sortie, _ = self._git("for-each-ref", "--format=%(refname)\t%(objectname)\t%(contents:subject)", "refs/verrou/")
        self.verrous, self.pcs = {}, {}
        for ligne in sortie.splitlines():
            ref, sha, sujet = (ligne.split("\t", 2) + ["", ""])[:3]
            nom = ref[len("refs/verrou/"):]
            try:
                d = json.loads(sujet)
            except ValueError:
                d = {}
            if not isinstance(d, dict):      # 11/12 : sujet « null » / nombre / liste = JSON valide mais pas un verrou (`None.get` : crash perso 10/12 10:00)
                d = {}
            if nom.startswith("pc-"):
                self.pcs[nom[3:]] = {"role": d.get("role"), "vu": d.get("vu", 0), "lecture": d.get("lecture", "toujours")}
            else:
                self.verrous[nom] = {"sha": sha, "pc": d.get("pc"), "etat": d.get("etat", "en_cours"), "expire": d.get("expire", 0),
                                     "ab_n": d.get("ab_n", 0), "ab_t": d.get("ab_t", 0)}
        return True

    # --- verrou par vidéo -----------------------------------------------------------------
    def _expire(self, v):
        return v["expire"] <= self.horloge()

    def prendre(self, vid):
        """True si cette vidéo est maintenant à ce PC (aucun autre ne la lira). False : prise par un autre, ou réseau coupé (prudence)."""
        if not self.lire():
            return False
        v = self.verrous.get(vid)
        if v and not self._expire(v):
            if v["pc"] == self.nom and v["etat"] == "en_cours":
                self.prises.add(vid)
                return True
            return False
        sha = self._commit({"pc": self.nom, "etat": "en_cours", "debut": int(self.horloge()), "expire": int(self.horloge() + self.ttl)})
        if not sha:
            return False
        ref = f"refs/heads/{PREFIXE}{vid}"
        if v:        # verrou périmé : on le remplace seulement s'il n'a pas changé entre-temps (comparer-et-remplacer)
            code, _, _ = self._git("push", "--quiet", f"--force-with-lease={ref}:{v['sha']}", "origin", f"{sha}:{ref}")
        else:        # verrou inexistant : la création d'une branche est refusée si un autre PC vient de la créer
            code, _, _ = self._git("push", "--quiet", "origin", f"{sha}:{ref}")
        if code == 0:
            self.prises.add(vid)
        return code == 0

    def terminer(self, vid):
        """La vidéo est lue et enregistrée ici : le verrou devient `fait` (mémoire de `fait_h` heures, le temps que les données arrivent sur
        main). Sans cela, un autre PC la relirait avant que le push de celui-ci soit passé."""
        if vid not in self.prises:
            return False
        sha = self._commit({"pc": self.nom, "etat": "fait", "expire": int(self.horloge() + self.ttl_fait)})
        if not sha:
            return False
        ref = f"refs/heads/{PREFIXE}{vid}"
        code, _, _ = self._git("push", "--quiet", "--force", "origin", f"{sha}:{ref}")
        self.prises.discard(vid)
        return code == 0

    def abandonner(self, vid):
        """Vidéo non traitée (erreur, anti-bot) : le verrou est supprimé, un autre PC (ou le prochain passage) peut la reprendre."""
        if vid not in self.prises:
            return False
        self.prises.discard(vid)
        code, _, _ = self._git("push", "--quiet", "origin", f":refs/heads/{PREFIXE}{vid}")
        return code == 0

    # --- jeton YouTube (un seul PC appelle yt-dlp à la fois) ---------------------------------
    def _poser_jeton(self, etat, duree_s, ancien=None, historique=None):
        """Écrit verrou/youtube. `ancien` (sha) : comparer-et-remplacer ; None : création (refusée si un autre PC vient de le créer) ;
        "force" : écrase (ce PC tient déjà le jeton)."""
        v = self.verrous.get(JETON) or {}
        n, t = historique or (v.get("ab_n", 0), v.get("ab_t", 0))       # mémoire des anti-bot : reportée à chaque écriture du jeton
        sha = self._commit({"pc": self.nom, "etat": etat, "expire": int(self.horloge() + duree_s), **({"ab_n": n, "ab_t": t} if n else {})})
        if not sha:
            return False
        ref = f"refs/heads/{PREFIXE}{JETON}"
        opt = ["--force"] if ancien == "force" else [f"--force-with-lease={ref}:{ancien}"] if ancien else []
        code, _, _ = self._git("push", "--quiet", *opt, "origin", f"{sha}:{ref}")
        return code == 0

    def etat_youtube(self):
        """(etat, pc, secondes restantes) du jeton, ou None s'il est libre (absent ou expiré). Réseau injoignable : None (prudence inverse :
        un PC seul ne doit pas s'arrêter faute de GitHub ; ses données ne partiront de toute façon qu'au retour du réseau)."""
        if not self.lire():
            return None
        v = self.verrous.get(JETON)
        if not v or self._expire(v):
            return None
        return v["etat"], v["pc"], int(v["expire"] - self.horloge())

    def prendre_youtube(self, journal=lambda m: None):
        """Prend le jeton (attend au plus `attente_s` si un autre PC le tient ou si la pause d'espacement court). Lève YoutubeOccupe
        si un anti-bot est signalé ou si l'attente est dépassée. Retourne True si le jeton est pris, False si le réseau est injoignable."""
        limite = self.horloge() + self.attente_s
        while True:
            if not self.lire():
                return False
            v = self.verrous.get(JETON)
            libre = not v or self._expire(v) or (v["pc"] == self.nom and v["etat"] == "en_cours")       # 26/12 : la pause vaut aussi pour ce PC
            if libre:
                if self._poser_jeton("en_cours", 2400, ("force" if v and v["pc"] == self.nom else v["sha"]) if v else None):
                    return True
            elif v["etat"] == "antibot":
                raise YoutubeOccupe(f"YouTube en pause sur le réseau (anti-bot signalé par {v['pc']}, encore {int((v['expire'] - self.horloge()) / 60) + 1} min)")
            if self.horloge() >= limite:
                raise YoutubeOccupe(f"YouTube occupé par {v['pc'] if v else '?'} depuis plus de {int(self.attente_s / 60)} min")
            attente = 30 if not v or v["etat"] == "en_cours" else min(max(v["expire"] - self.horloge(), 1) + 1, 30)
            journal(f"  YouTube : jeton tenu par {v['pc'] if v else '?'} ({v['etat'] if v else '?'}), attente {int(attente)} s")
            self.dormir(attente)

    def rendre_youtube(self):
        """Fin de l'appel yt-dlp : le jeton passe en « pause » `espacement_s` secondes (aucun PC n'appelle YouTube d'ici là)."""
        return self._poser_jeton("pause", (self.regime_prudent() or {}).get("espacement_s", self.espacement_s), "force")

    def regime_prudent(self):
        """16/12 : {"max", "espacement_s"} pendant `prudent_s` après le dernier anti-bot du réseau (mémoire dans verrou/youtube), sinon None.
        Cause (15-16/12) : 3 passages de 5-6 téléchargements d'affilée ont chacun fini en « not a bot » ; à plein régime, après un 1er anti-bot,
        la limite de YouTube se rouvre à chaque rafale."""
        v = self.verrous.get(JETON) or {}
        if v.get("ab_n") and 0 <= self.horloge() - v.get("ab_t", 0) < self.prudent_s:
            return {"max": self.prudent_max, "espacement_s": max(self.espacement_s, self.prudent_espacement_s)}
        return None

    def signaler_antibot(self):
        """Anti-bot reçu ici : tous les PC arrêtent d'appeler YouTube pendant `antibot_s` secondes, doublées à chaque nouvel anti-bot
        dans les `prudent_s` secondes (plafond `antibot_max_s`)."""
        v = self.verrous.get(JETON) or {}
        n = (v.get("ab_n", 0) + 1) if self.regime_prudent() else 1
        return self._poser_jeton("antibot", min(self.antibot_s * 2 ** (n - 1), self.antibot_max_s), "force", (n, int(self.horloge())))

    @contextmanager
    def jeton_youtube(self, journal=lambda m: None, signaler=True):
        """`with reseau.jeton_youtube():` autour de chaque appel yt-dlp. Imbriqué : un seul jeton. Anti-bot dans le bloc : signalé au réseau."""
        if self.jeton_tenu:
            self.jeton_tenu += 1
            try:
                yield
            finally:
                self.jeton_tenu -= 1
            return
        pris = self.prendre_youtube(journal)
        self.jeton_tenu = 1
        antibot = False
        try:
            yield
        except Exception as e:
            t = str(e).lower()
            antibot = "confirm your age" not in t and any(m in t for m in ("429", "too many requests", "not a bot", "pass-cookies", "sign in to confirm"))
            raise
        finally:
            self.jeton_tenu = 0
            if pris:
                (self.signaler_antibot if antibot and signaler else self.rendre_youtube)()

    # --- battement de cœur et secours -----------------------------------------------------
    def liberer_fait(self, vid):
        """05/12 : relecture posée par le principal : le verrou `fait` d'une lecture précédente (mémoire de `fait_h` heures) ne doit pas bloquer
        la nouvelle lecture. Supprimé seulement s'il est `fait` et inchangé (comparer-et-supprimer) ; un verrou `en_cours` (lecture en cours ailleurs)
        est laissé. Retourne True si un verrou a été levé."""
        if not self.lire():
            return False
        v = self.verrous.get(vid)
        if not v or v["etat"] != "fait":
            return False
        ref = f"refs/heads/{PREFIXE}{vid}"
        code, _, _ = self._git("push", "--quiet", f"--force-with-lease={ref}:{v['sha']}", "origin", f":{ref}")
        return code == 0

    def battement(self):
        sha = self._commit({"pc": self.nom, "role": self.role, "vu": int(self.horloge()), "lecture": self.lecture})
        if not sha:
            return False
        code, _, _ = self._git("push", "--quiet", "--force", "origin", f"{sha}:refs/heads/{PREFIXE_PC}{self.nom}")
        return code == 0

    def principal_silencieux(self):
        """True si aucun PC `principal` n'a donné signe de vie depuis `silence_h` (ou n'a jamais été vu) : le renfort prend le relais."""
        vus = [p["vu"] for n, p in self.pcs.items() if p.get("role") == "principal" and n != self.nom]
        return not vus or self.horloge() - max(vus) > self.silence

    def renfort_actif(self):
        """True si un PC `renfort` a donné signe de vie depuis moins de `silence_h` (il peut lire les vidéos à la place du principal)."""
        return any(p.get("role") == "renfort" and self.horloge() - p.get("vu", 0) <= self.silence for n, p in self.pcs.items() if n != self.nom)

    def peut_lire(self):
        """Lecture des vidéos par CE PC ? Réglage `pc_lecture` : "toujours" (défaut) ; "secours" (PC faible : il laisse la lecture aux renforts vivants
        et ne lit qu'en secours, quand aucun renfort n'a donné signe de vie depuis `silence_h`). Un renfort lit toujours."""
        if self.repartition:         # 06/12 : chaque PC lit sa part (poids) ; « secours » n'a plus d'effet
            return True
        return self.role == "renfort" or self.lecture != "secours" or not self.renfort_actif()

    def _rang(self, nom, lecture):
        """Rang de lecture d'un PC : (PC en secours ?, priorité) ; plus petit = lit en premier la file."""
        return (lecture == "secours", PRIORITE.get(nom if nom.startswith("pc-") else f"pc-{nom}", 9))

    def meilleur_vivant(self):
        """True si un autre PC qui lit AVANT ce PC a donné signe de vie depuis moins de `silence_h` (il prend la tête de la file)."""
        moi = self._rang(self.nom, self.lecture)
        return any(self.horloge() - p.get("vu", 0) <= self.silence and self._rang(n, p.get("lecture", "toujours")) < moi
                   for n, p in self.pcs.items() if n != self.nom and n != self.nom.removeprefix("pc-"))

    # --- répartition par poids (06/12) ---------------------------------------------------------
    def proprietaire(self, vid):
        """PC propriétaire d'une vidéo : hachage stable de l'identifiant, réparti selon les poids (identique sur les 3 PC)."""
        poids = sorted((k, int(v)) for k, v in self.repartition["poids"].items() if int(v) > 0)
        total = sum(v for _, v in poids)
        x = int(hashlib.sha1(vid.encode("utf-8")).hexdigest()[:12], 16) % total
        for k, v in poids:
            if x < v:
                return k
            x -= v
        return poids[-1][0]

    def present(self, nom):
        """Le PC `nom` lira-t-il bientôt sa part ? Oui s'il a donné un battement depuis `present_min` (il tourne sans doute) ou si son prochain
        passage prévu (pc_horaires.json) tombe dans moins de `reprise_min`. Sinon il est absent : les autres PC lisent sa part."""
        rep, cle = self.repartition, _cle_pc(nom)
        vu = max([p.get("vu", 0) for n, p in self.pcs.items() if _cle_pc(n) == cle] or [0])
        if self.horloge() - vu <= rep.get("present_min", 60) * 60:
            return True
        regle = (rep.get("horaires") or {}).get(cle)
        if not regle:
            return False
        try:
            from datetime import datetime
            import pc_horaires
            from semaine import PARIS
            maintenant = datetime.fromtimestamp(self.horloge(), PARIS)
            # 08/12 : un PC qui a MANQUÉ un passage prévu (aucun battement depuis ce créneau + `manque_min`) est muet, pas « bientôt de retour » :
            # sinon sa part (ex. lycée muet depuis 13h, passages de 15h et 17h) restait non lue tant que son prochain créneau tombait dans `reprise_min`.
            dernier = datetime.fromtimestamp(vu, PARIS) if vu else None
            if pc_horaires.manques(regle, dernier, maintenant, cfg_tolerance=rep.get("manque_min", 20)):
                return False
            suivant = pc_horaires.prochain(regle, maintenant)
        except Exception:
            return False
        return bool(suivant) and (suivant - maintenant).total_seconds() <= rep.get("reprise_min", 90) * 60

    def _ordonner_poids(self, videos):
        moi = _cle_pc(self.nom)
        a_moi = [v for v in videos if self.proprietaire(v) == moi]
        absents = {}
        reprises = []
        for v in reversed(videos):           # part des absents : par la fin (moins de collisions avec un autre PC qui la reprend aussi)
            p = self.proprietaire(v)
            if p != moi and absents.setdefault(p, not self.present(p)):
                reprises.append(v)
        self.laissees_part = len(videos) - len(a_moi) - len(reprises)
        return a_moi + reprises

    def ordonner(self, videos):
        """Ordre de travail de ce PC. 06/12, répartition par poids active : sa part (ordre normal) puis la part des PC absents (par la fin) ;
        la part d'un PC présent est laissée. Sinon (ancien fonctionnement) : Principal : l'ordre normal (candidates top 10 d'abord). Renfort : par la fin si un PC qui lit avant lui est vivant
        (05/12 : boulot devant lycée ; le perso en secours ne compte pas : il ne lit pas tant qu'un renfort vit), sinon l'ordre normal (secours)."""
        videos = list(videos)
        if getattr(self, "toute_la_file", False):     # 08/12 : lancé à la main (--toute-la-file) : toute la file, parts des autres PC comprises ; les verrous par vidéo évitent les doublons
            self.laissees_part = 0
            return videos
        if self.repartition:
            return self._ordonner_poids(videos)
        if self.role == "renfort" and self.meilleur_vivant():
            return videos[::-1]
        return videos

    def nettoyer(self, age_h=48):
        """Supprime les verrous `fait` ou périmés depuis plus de `age_h` heures (sans effet sur les battements)."""
        n = 0
        for vid, v in list(self.verrous.items()):
            if self.horloge() - v["expire"] > age_h * 3600:
                code, _, _ = self._git("push", "--quiet", "origin", f":refs/heads/{PREFIXE}{vid}")
                n += code == 0
        return n

    def resume(self):
        """Texte pour le journal : qui est vivant, combien de verrous."""
        vus = ", ".join(f"{n} ({p.get('role')}, vu il y a {int((self.horloge() - p['vu']) / 60)} min)" for n, p in sorted(self.pcs.items())) or "aucun autre"
        actifs = sum(1 for v in self.verrous.values() if not self._expire(v))
        return f"Réseau de PC : ce PC = {self.nom} ({self.role}) ; PC vus : {vus} ; {actifs} verrou(s) actif(s)"
