# Contrôle automatique des passages (discussion 7)

Tâche planifiée Claude « Contrôle SLA quotidien », chaque jour à 08:21 (Paris), après les passages de la veille. Un rapport par jour : `docs/controle/AAAA-MM-JJ.md` (date du contrôle). Zone de la tâche : elle n'écrit que `docs/controle/` et `suivi/tache-planifiee.md`, sans modifier de code ni de données. Pas de rapport = la tâche n'a pas tourné (à signaler).

## Horaires contrôlés (27/11/2026)
- GitHub daily : 18:00 Paris ; weekly : jeudi 01:00.
- PC (Planificateur) : quotidien 19:30, 21:30, 23:30 ; hebdomadaire jeudi 01:15 ; relance ponctuelle (anti-bot, une par soir ; relance manquée de plus de 2 h = annulée).
- Mercredi, après le lancement public : contrôle 23:30, post 23:45 (retenu si problème).

## Points contrôlés (semaine en cours, et semaine écoulée si non gelée)
1. Passage GitHub de la veille fait (`_meta.json` `passages.daily`) et avant le 1er passage PC.
2. Blocs PC de la veille (`_rapport_pc.md`) : un bloc « Lancement : planificateur » à 19:30, 21:30, 23:30 ; aucun à une autre heure ; relances et reports cohérents.
3. Anti-bot : nombre de passages incomplets, vidéos traitées, `en_cours` restantes, candidates au top 10 restantes (évolution sur 3 jours).
4. Critère de gel n° 3 : seuls les passages planifiés sur semaine non vide comptent ; état avant le jeudi.
5. Classements publiés (`poc.json`, `bot.json`, `gb.json` ; HOTM arrêté le 28/11) : checklist Classements du skill (tri, une ligne par chaîne, `rank` seulement sur `sur`, écarts improbables) ; POC : ordre palier, Goal Progress, Rank Score (CONTEXTE §3).
6. Erreurs bloquantes, JSON abîmés, conflits git notés dans les rapports.
7. Pause anti-bot : `data/pc_pause_antibot.json` (absent, ou `jusqu_a` dans le passé = pas de pause ; un fichier périmé n'est pas une alerte) ; une pause affichée alors qu'un passage a téléchargé = incohérence à signaler.
8. Santé du dépôt : dernières exécutions des workflows (`git log` des commits `données:` et fusions ; échec de `Contrôle de la base` ou `Contrôle du site` = alerte), `python3 pipeline/check_db.py` (0 erreur), cohérence `_rapport.md` ↔ lignes des classements (même nombre de lignes).

9. Réseau des 3 PC (perso, lycée, boulot) : lancer `python3 pipeline/controle_reseau.py` (lit `docs/etat_pc.md`, `data/pcs/*.json`, `processed.json` ; sans réseau). Il donne le verdict, la dernière activité et le dernier passage poussé par PC, les erreurs (yt-dlp/ffmpeg/tesseract/anti-bot/git), les verrous bloqués, les classements POC/BOT/GB présents et les vidéos `en_cours`. Compléter à la main seulement si `docs/etat_pc.md` date de plus de 5 h (workflow « État des PC » en panne) ou si un PC principal est muet.

## Sortie
- Le rapport commence par **une ligne de verdict** (« OK » ou « ALERTE : … »), puis une section « À faire par Alexis » qui ne liste que ce que lui seul peut faire (rien = « Rien »). Détail par point après, 20 lignes max.
- Tout OK : poster « OK » en une ligne dans le chat projet, rien d'autre. Alerte : seulement l'alerte et l'action.
- Rapport court (20 lignes max) : OK / alerte par point, avec fichier et ligne.
- Section finale « À signaler au chat central » : une ligne par problème (domaine, preuve, action proposée). Plus de boîtes.
- `suivi/tache-planifiee.md` mis à jour seulement si l'état change.
