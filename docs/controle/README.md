# Contrôle automatique des passages (discussion 7)

Tâche planifiée Claude « Contrôle quotidien Shadow Ledger », chaque jour à 08:00 (Paris), après les passages de la veille. Un rapport par jour : `docs/controle/AAAA-MM-JJ.md` (date du contrôle). Zone de la tâche : elle n'écrit que `docs/controle/` et `suivi/tache-planifiee.md`, sans modifier de code ni de données. Pas de rapport = la tâche n'a pas tourné (à signaler).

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

9. Réseau des 3 PC (perso, lycée, boulot) : lancer `python3 pipeline/controle_reseau.py` (lit `docs/etat_pc.md`, `data/pcs/*.json`, `processed.json` ; sans réseau). Il donne le verdict, la dernière activité et le dernier passage poussé par PC, les erreurs (yt-dlp/ffmpeg/tesseract/anti-bot/git), les verrous bloqués, les classements POC/BOT/GB présents et les vidéos `en_cours`. Compléter à la main seulement si `docs/etat_pc.md` date de plus de 5 h (workflow « État des PC » en panne) ou si un PC principal est muet.

## Sortie
- Le rapport commence par **une ligne de verdict** (« OK » ou « ALERTE : … »), puis une section « À faire par Alexis » qui ne liste que ce que lui seul peut faire (rien = « Rien »). Détail par point après, 20 lignes max.
- Tout OK : poster « OK » en une ligne dans le chat projet, rien d'autre. Alerte : seulement l'alerte et l'action.
- Rapport court (20 lignes max) : OK / alerte par point, avec fichier et ligne.
- Section finale « À signaler au chat central » : une ligne par problème (domaine, preuve, action proposée). Plus de boîtes.
- `suivi/tache-planifiee.md` mis à jour seulement si l'état change.
