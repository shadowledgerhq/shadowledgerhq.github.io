"""Plusieurs PC, un seul pipeline : verrou par vidéo et battement de cœur, via des branches git `verrou/…` (aucun fichier dans data/).

Principe : pousser une branche qui n'existe pas encore est ATOMIQUE sur GitHub (un seul PC y arrive). La branche
`verrou/<id_video>` est le verrou d'une vidéo ; son message (JSON) dit qui l'a pris, jusqu'à quand et dans quel état
(`en_cours` | `fait`). La branche `verrou/pc-<nom>` est le battement de cœur d'un PC (dernière heure vue). Ces branches ne
touchent ni `main` ni data/ : aucun conflit possible, et le workflow de fusion automatique (`claude/**` seulement) les ignore.

Rôles : `principal` (pc perso) traite la file dans l'ordre normal ; `renfort` (pc lycée, pc boulot) la prend par la FIN, sauf si le
principal n'a plus donné signe de vie depuis `silence_principal_h` heures : alors le renfort prend la file dans l'ordre normal (secours).
Sans réglage `pc_nom` dans pc_local.json, rien de tout cela n'est actif : le PC se comporte comme avant (un seul PC).

Réglages (pipeline/config/pc_local.json, propre à chaque PC) : {"pc_nom": "pc-perso", "pc_role": "principal"} ; facultatifs :
"verrou_min" (durée d'un verrou, défaut 90), "verrou_fait_h" (mémoire d'une vidéo faite non encore poussée, défaut 6), "silence_principal_h" (défaut 3)."""
import json
import os
import subprocess
import time

PREFIXE = "verrou/"
PREFIXE_PC = "verrou/pc-"
ROLES = ("principal", "renfort")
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
                  silence_h=pc_cfg.get("silence_principal_h", 3), lecture=pc_cfg.get("pc_lecture", "toujours"), **kw)


class Reseau:
    def __init__(self, racine, nom, role="principal", verrou_min=90, fait_h=6, silence_h=3, horloge=time.time, delai_s=60, lecture="toujours"):
        self.racine, self.nom, self.role = racine, nom, role
        self.ttl, self.ttl_fait, self.silence = verrou_min * 60, fait_h * 3600, silence_h * 3600
        self.horloge, self.delai_s, self.lecture = horloge, delai_s, lecture
        self.verrous = {}            # id_video -> {"sha", "pc", "etat", "expire"} lus au dernier `lire()`
        self.pcs = {}                # nom -> {"role", "vu"}
        self.prises = set()

    # --- git ----------------------------------------------------------------------------
    def _git(self, *args, entree=None):
        try:
            r = subprocess.run(["git", *args], cwd=self.racine, capture_output=True, text=True, input=entree,
                               stdin=None if entree is not None else subprocess.DEVNULL, timeout=self.delai_s, env={**os.environ, **ENV_GIT})
        except subprocess.TimeoutExpired:
            return 124, "", "sans réponse (réseau ?)"
        return r.returncode, r.stdout, r.stderr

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
            if nom.startswith("pc-"):
                self.pcs[nom[3:]] = {"role": d.get("role"), "vu": d.get("vu", 0)}
            else:
                self.verrous[nom] = {"sha": sha, "pc": d.get("pc"), "etat": d.get("etat", "en_cours"), "expire": d.get("expire", 0)}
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

    # --- battement de cœur et secours -----------------------------------------------------
    def battement(self):
        sha = self._commit({"pc": self.nom, "role": self.role, "vu": int(self.horloge())})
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
        return self.role == "renfort" or self.lecture != "secours" or not self.renfort_actif()

    def ordonner(self, videos):
        """Ordre de travail de ce PC. Principal : l'ordre normal (candidates top 10 d'abord). Renfort : par la fin, pour ne pas lire en même
        temps que le principal ; si le principal est muet, l'ordre normal (secours)."""
        videos = list(videos)
        if self.role == "renfort" and not self.principal_silencieux():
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
