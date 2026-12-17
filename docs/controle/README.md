# Contrôle automatique des passages (discussion 7)

Tâche planifiée Claude « Contrôle quotidien Shadow Ledger », chaque jour à 08:30 (Paris), après les passages de la veille et le passage PC de 08:00. Un rapport par jour : `docs/controle/AAAA-MM-JJ.md` (date du contrôle). Zone de la tâche : elle n'écrit que `docs/controle/` et `suivi/tache-planifiee.md`, sans modifier de code ni de données. Pas de rapport = la tâche n'a pas tourné (à signaler).

## Horaires contrôlés (05/12/2026, heure de Paris)
- GitHub Actions (départ possible avec ~45 min de retard) : midi 12:00 ; daily 18:00 ; weekly jeudi 01:00 ; veille Netmarble + slagate 11:45 et 23:45 ; état des PC 06:45 et 18:45 (hiver ; 07:45 et 19:45 en été) + à chaque note de PC poussée.
- pc perso (principal, Planificateur) : quotidien 08:00, 16:00, 00:00, sauf la nuit de mercredi à jeudi : mercredi 22:00 au lieu de 00:00 ; hebdomadaire jeudi 01:00 (attend jusqu'à 60 min le weekly GitHub avant de geler : ligne « passage GitHub hebdomadaire attendu/absent » dans le rapport) ; relance ponctuelle (anti-bot ; manquée de plus de 2 h = annulée).
- pc boulot (renfort) : toutes les 2 h de 08:00 à 22:00 ; pc lycée (renfort) : toutes les 2 h de 09:00 à 23:00. Renforts = lecture des vidéos seulement (blocs dans `data/pcs/<nom>.json`).
- Mercredi, après le lancement public : contrôle 23:30, post 23:45 (retenu si problème).

## Points contrôlés (semaine en cours, et semaine écoulée si non gelée)
1. Passages GitHub de la veille faits (`_meta.json` `passages.midi` et `passages.daily`) ; le passage PC de 00:00 (mercredi 22:00) vient après le daily.
2. Blocs du pc perso sur les dernières 24 h (`_rapport_pc.md`) : un bloc « Lancement : planificateur » à 08:00, 16:00 et 00:00 (mercredi 22:00) ; aucun à une autre heure ; relances cohérentes. Un passage lancé trop tard (PC éteint) apparaît à l'heure du réveil : le signaler sans alerte.
3. Anti-bot : nombre de passages incomplets, vidéos traitées, `en_cours` restantes, candidates au top 10 restantes (évolution sur 3 jours).
4. Critère de gel n° 3 : seuls les passages planifiés sur semaine non vide comptent ; état avant le jeudi.
5. Classements publiés (`poc.json`, `bot.json`, `gb.json` ; HOTM arrêté le 28/11) : checklist Classements du skill (tri, une ligne par chaîne, `rank` seulement sur `sur`, écarts improbables) ; POC : ordre palier, Goal Progress, Rank Score (CONTEXTE §3).
6. Erreurs bloquantes, JSON abîmés, conflits git notés dans les rapports.
7. Pause anti-bot : `data/pc_pause_antibot.json` (absent, ou `jusqu_a` dans le passé = pas de pause ; un fichier périmé n'est pas une alerte) ; une pause affichée alors qu'un passage a téléchargé = incohérence à signaler.
8. Santé du dépôt : dernières exécutions des workflows (`git log` des commits `données:` et fusions ; échec de `Contrôle de la base` ou `Contrôle du site` = alerte), `python3 pipeline/check_db.py` (0 erreur), cohérence `_rapport.md` ↔ lignes des classements (même nombre de lignes).

10. Veille (`data/veille/etat.json`, écrit à chaque veille de 11:45 et 23:45) : `verifie_le` de moins de 13 h, `slagate` = `ok` et `slagate_json` = true. Sinon ALERTE « veille slagate en échec » (le forum Netmarble peut rester OK). Fichier absent = la veille n'a pas tourné depuis le 05/12.

9. Réseau des 3 PC (perso, lycée, boulot) : lancer `python3 pipeline/controle_reseau.py` (lit `docs/etat_pc.md`, `data/pcs/*.json`, `processed.json` ; sans réseau). Il donne le verdict, la dernière activité et le dernier passage poussé par PC, les erreurs (yt-dlp/ffmpeg/tesseract/anti-bot/git), les verrous bloqués, les classements POC/BOT/GB présents et les vidéos `en_cours`. Compléter à la main seulement si `docs/etat_pc.md` date de plus de 5 h (workflow « État des PC » en panne) ou si un PC est signalé muet (la commande à lancer est dans A_FAIRE).

10. Veille Netmarble/slagate : dernier passage de `veille-netmarble.yml` (11:45 / 23:45, `git log` + fichiers `data/veille/`), nouveautés (lire seulement `a_traiter.md` et le diff depuis la veille), erreurs du workflow ou dates « None ».
10 bis. **Nouveautés (17/12, demande d'Alexis : toute nouveauté détectée lui est signalée)** : `python3 tools/nouveautes.py 2` puis lire `data/veille/nouveautes.md` (notices Netmarble/slagate des 2 derniers jours, textes dans `data/veille/textes/`, vidéos BOT « à vérifier »). Si le fichier ne dit pas « Aucune nouveauté » : la ligne de verdict contient « NOUVEAUTÉS : <titres> », et la section « À signaler au chat central » reprend chaque nouveauté avec son impact (règle de mode, éléments, avantage élémentaire…) ; un mode absent des règles de la semaine (ex. BOT sans règle d'éléments) en fait partie. Une note « à traiter » vieille de plus de 2 jours reste signalée tant qu'elle n'est pas dans `patches.json`. Message du chat projet : nouveautés en tête, jamais seulement « OK ».
11. Changements du dépôt depuis la veille : `git log --since=yesterday --oneline` (résumé en 2-3 lignes par auteur/branche), nouvelles branches `claude/*` et `verrou/*`, PR ouvertes ou fusions auto échouées. Lecture ciblée, pas de relecture du code.
12. Tâches des 3 PC vs calendrier (`docs/contexte/06-calendrier.md`) : à partir de `controle_reseau.py` et `docs/etat_pc.md`, vérifier que chaque PC a tourné aux horaires attendus (perso 08/16/00 h, mercredi 22 h ; boulot 2 h de 08 à 22 h ; lycée 2 h de 09 à 23 h) et signaler tout écart ou horaire non conforme au calendrier.

13. **Excel du classement (chaque matin, demande d'Alexis du 05/12)** : `pip install -q openpyxl` ; `python3 pipeline/export_excel.py [semaine en cours AAAA-MM-JJ] --sortie /tmp/excel-matin` (sans semaine = dernière de `data/runs/`) ; copier `classements.xlsx` vers `/mnt/project-files/classements/classements-<semaine>-<AAAA-MM-JJ>-<HHMM>UTC.xlsx` (ne jamais écraser ni supprimer les anciens ; ne pas committer l'Excel). Échec du script = le dire dans le rapport, jamais d'Excel ancien présenté comme à jour. Dans le rapport : semaine, onglets remplis (GB tableau unique sûr + à vérifier, POC, BOT), date des dernières données.

14. **Activité par PC (demande d'Alexis du 06/12)** : `git fetch --unshallow origin main` si `git rev-parse --is-shallow-repository` = true (sinon l'historique est tronqué et les chiffres faux), puis `python3 pipeline/activite_pc.py` (24 h, heure de Paris). Copier son tableau tel quel dans le rapport, dans le message au chat et en tête de la section « À signaler » : pour chacun des 3 PC, passages, vidéos lues, vidéos écartées, échecs, dernier passage, plus la ligne « Fiabilité ». Un écart entre commits et instantanés est dit tel quel, jamais lissé. Un PC à 0 passage sur 24 h = ALERTE (le point 12 donne l'horaire attendu). Limites connues : un passage dont l'instantané est écrasé avant le push n'est pas vu ; « lues » = vidéos entrées dans `_lectures.json`/rotations, « écartées » = rejetées sans lecture.

15. **Tableau de bord chiffré (17/12)** : après les points 13 et 14, `python3 pipeline/tableau_bord.py` (le jeudi : lancer d'abord pytest au point « Tests » de l'audit, puis `python3 pipeline/tableau_bord.py --tests "N passés, M échecs"` avec les chiffres mesurés ; les autres jours la dernière mesure est reprise). Il écrit `docs/TABLEAU_DE_BORD.md`, `data/tableau_bord_historique.jsonl` et le journal des passages. Dans le rapport : 3 lignes de tendance (sûres semaine courante vs base du 10/12, file, délai médian) copiées du tableau ; joindre `docs/TABLEAU_DE_BORD.md` au message avec l'Excel. Committer ces trois fichiers de données/doc seulement (exception à « pas de modification de données » : ce sont des sorties du tableau). Un chiffre « — » reste « — » ; la barre « sûr » n'est jamais touchée.

## Jeudi : audit complet
Appliqué en plus des points 1 à 15 quand la date du jour est un **jeudi** (Paris). Modèle : check-up du 05/12/2026 (`/mnt/project-files/checkup/` du Projet, ou rapport précédent du jeudi). Rapport jusqu'à **60 lignes** (verdict en tête, puis [V] vérifié / [H] supposé). Lecture ciblée : seulement ce qui a changé depuis le dernier audit (`git diff --stat` depuis la date du dernier audit), sauf pour les contrôles automatiques ci-dessous.
- Tests : `pip install opencv-python-headless` puis `python3 -m pytest -q pipeline/tests` ; relancer seulement les échecs. `python3 pipeline/check_db.py` (0 erreur).
- Validité : tous les `*.json` se chargent ; tous les workflows `.github/workflows/*.yml` sont du YAML valide ; dernières exécutions sans échec durable.
- Secrets : aucune clé API, jeton, clé privée, cookie ou `.env` dans le code (recherche par motifs) ; clé YouTube seulement en secret GitHub.
- Site : pages présentes, `noindex` + `robots.txt`, liens internes valides, rien de public sans feu vert d'Alexis.
- Liens : les renvois de fichiers de `docs/CONTEXTE.md`, `CLAUDE.md`, `docs/contexte/*` et guides pointent vers des fichiers existants (hors mentions historiques).
- Branches : nombre de branches distantes, taille de `.git`, branches `claude/*` anciennes, verrous `verrou/*` expirés ; proposer le nettoyage sans supprimer.
- Vie privée : noms d'utilisateur Windows, chemins personnels, e-mails ou données personnelles dans les fichiers suivis (dépôt public).
- Cohérence : instructions de `docs/CONTEXTE.md`, `CLAUDE.md`, `docs/contexte/06-calendrier.md` et du skill ne se contredisent pas (horaires, zones, règles) ; `suivi/*.md` ≤ 30 lignes et à jour.
- Docs périmées : documents citant un état révolu (HOTM, boîtes, ancien calendrier, vieilles semaines) ; fichiers lourds suivis par git (> 3 Mo).
- Rapport : `docs/controle/AAAA-MM-JJ.md` avec sections « Vérifié OK », « Corrigé » (seulement `docs/controle/`), « Restant / à décider » (numéroté, hors zone → chat central). Aucune correction de code ou de données.

## Sortie
- Branche `claude/controle-AAAA-MM-JJ` ; la tâche ne modifie ni code ni données et ne publie rien.
- Le rapport commence par **une ligne de verdict** (« OK » ou « ALERTE : … »), puis une section « À faire par Alexis » qui ne liste que ce que lui seul peut faire (rien = « Rien »). Détail par point après (20 lignes max, 60 le jeudi).
- Tout OK : poster « OK » en une ligne dans le chat projet, rien d'autre. Alerte : seulement l'alerte et l'action. **Dans tous les cas, joindre l'Excel du point 13 au message** (`attached_outputs`, kind file, chemin absolu du .xlsx copié dans `/mnt/project-files/classements/`).
- Rapport court (20 lignes max ; 60 le jeudi) : OK / alerte par point, avec fichier et ligne.
- Section finale « À signaler au chat central » : une ligne par problème (domaine, preuve, action proposée). Plus de boîtes.
- `suivi/tache-planifiee.md` mis à jour seulement si l'état change.

## Tableau de bord chiffré (17/12)
Chaque matin, après les points ci-dessus : `python3 pipeline/tableau_bord.py` (ajouter `--tests "N passés, M échecs"` le jeudi après pytest), puis joindre `docs/TABLEAU_DE_BORD.md` à l'Excel et citer les lignes « = aucun progrès » / « ▼ pire » telles quelles dans le rapport du jour. Base figée : `data/tableau_bord_base.json` (ne pas refaire sans accord).
