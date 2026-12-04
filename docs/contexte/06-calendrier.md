# Contexte SLA — 06 Calendrier automatique (§5)

## 5. Calendrier automatique (heure de Paris)

| Quand | Quoi | Où |
| --- | --- | --- |
| Tous les jours 18h00 | Passage GitHub (`daily.yml`, crons 16:00Z / 17:00Z) : recherche YouTube, tris 1-2, classement, mise à jour du site | GitHub Actions |
| Tous les jours 19h30, 21h30, 23h30 | Passage PC : tris 3-4, builds du top 10, relevé de rotation (YouTube bloque le téléchargement depuis le cloud) | PC d'Alexis (Planificateur, vérifié le 27/11/2026) |
| Après un anti-bot | Relance ponctuelle 2 h plus tard, une par jour ; manquée de plus de 2 h = annulée | PC d'Alexis |
| Jeudi 01h00 (GitHub) puis 01h15 (PC) | Passage final : classement de la semaine figé et archivé, nouvelle semaine ouverte | GitHub Actions + PC d'Alexis |
| Tous les jours 08h21 | Contrôle des résultats : rapport `docs/controle/AAAA-MM-JJ.md` (points : `docs/controle/README.md`) | Tâche planifiée Claude |
| Mercredi (après lancement) | Contrôle 23h30, posts du classement (X, Discord) 23h45 ; vidéos de la semaine | Tâche planifiée Claude / Alexis |

Note technique : les horaires GitHub Actions sont en UTC ; gérer le passage heure d'été / heure d'hiver. Le passage PC suit le passage GitHub du jour (garde-fou : sans passage GitHub du jour, le passage PC est reporté de 30 min, 2 fois au plus). Calendrier confirmé par la discussion 7 le 28/11/2026.
