# Contexte SLA — 06 Calendrier automatique (§5)

## 5. Calendrier automatique (heure de Paris)

| Quand | Quoi | Où |
| --- | --- | --- |
| Tous les jours 12h00 | Passage de midi (`midi.yml`) : même travail que le daily, sans marquer `passages.daily` | GitHub Actions |
| Tous les jours 18h00 | Passage GitHub (`daily.yml`, crons 16:00Z / 17:00Z) : recherche YouTube, tris 1-2, classement, mise à jour du site | GitHub Actions |
| Tous les jours 11h45 et 23h45 | Veille Netmarble + slagate (`veille-netmarble.yml`) | GitHub Actions |
| Tous les jours 08h00, 16h00, 00h00 (nuit de mercredi à jeudi : 23h30) | Passage du pc perso (principal) : classement, tris 3-4 en secours, builds, rotation (YouTube bloque le téléchargement depuis le cloud) | pc perso (Planificateur, horaires du 05/12/2026) |
| Boulot : toutes les 2 h de 08h40 à 22h40 ; lycée : 09h10, 13h10, 17h10, 21h10 | Renforts : lecture des vidéos (OCR) seulement | pc boulot, pc lycée |
| Après un anti-bot | Relance ponctuelle 2 h plus tard ; manquée de plus de 2 h = annulée | PC d'Alexis |
| Jeudi 01h00 (GitHub) puis 02h00 (pc perso) | Passage final : classement de la semaine figé et archivé, nouvelle semaine ouverte | GitHub Actions + pc perso |
| 2 fois par jour (06h45 et 18h45 en hiver) + à chaque note de PC | Page d'état des PC `docs/etat_pc.md` (`etat-pc.yml`) | GitHub Actions |
| Tous les jours 08h00 | Contrôle des résultats : rapport `docs/controle/AAAA-MM-JJ.md` (points : `docs/controle/README.md`) | Tâche planifiée Claude |
| Mercredi (après lancement) | Contrôle 23h30, posts du classement (X, Discord) 23h45 ; vidéos de la semaine | Tâche planifiée Claude / Alexis |

Note technique : les horaires GitHub Actions sont en UTC ; gérer le passage heure d'été / heure d'hiver. Garde-fou : un passage PC planifié après 18h sans passage GitHub du jour est reporté de 30 min, 2 fois au plus (ne concerne plus que le mercredi 23h30). Calendrier changé par Alexis le 05/12/2026.
