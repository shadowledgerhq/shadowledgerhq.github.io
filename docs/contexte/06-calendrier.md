# Contexte SLA — 06 Calendrier automatique (§5)

## 5. Calendrier automatique (heure de Paris)

| Quand | Quoi | Où |
| --- | --- | --- |
| Tous les jours 12h00 | Passage de midi (`midi.yml`) : même travail que le daily, sans marquer `passages.daily` | GitHub Actions |
| Tous les jours 18h00 | Passage GitHub (`daily.yml`, crons 16:00Z / 17:00Z) : recherche YouTube, tris 1-2, classement, mise à jour du site | GitHub Actions |
| Tous les jours 11h45 et 23h45 | Veille Netmarble + slagate (`veille-netmarble.yml`) | GitHub Actions |
| Tous les jours 08h00, 16h00, 00h00 (mercredi : 22h00 au lieu de 00h00) | Passage du pc perso (principal) : classement, tris 3-4 en secours, rotation (YouTube bloque le téléchargement depuis le cloud). Builds : plus sur le perso (4 Go), voir ligne suivante | pc perso (Planificateur, horaires du 05/12/2026) |
| Boulot : toutes les 2 h de 08h00 à 22h00 ; lycée : toutes les 2 h de 09h00 à 23h00 | Renforts : lecture des vidéos (OCR). Boulot seulement (06/12) : builds de la semaine (étape 2) en fin de passage, au plus toutes les 8 h (`etape2.json` > `auto_pc`) | pc boulot, pc lycée |
| Après un anti-bot | Relance ponctuelle 2 h plus tard ; manquée de plus de 2 h = annulée | PC d'Alexis |
| Jeudi 01h00 (GitHub et pc perso ; le PC attend le passage GitHub, 60 min au plus, avant de geler) | Passage final : classement de la semaine figé et archivé, nouvelle semaine ouverte | GitHub Actions + pc perso |
| 2 fois par jour (06h45 et 18h45 en hiver) + à chaque note de PC | Page d'état des PC `docs/etat_pc.md` (`etat-pc.yml`) | GitHub Actions |
| Tous les jours 08h30 | Contrôle des résultats : rapport `docs/controle/AAAA-MM-JJ.md` (points : `docs/controle/README.md`) | Tâche planifiée Claude |
| Mercredi (après lancement) | Contrôle 23h30, posts du classement (X, Discord) 23h45 ; vidéos de la semaine | Tâche planifiée Claude / Alexis |

Note technique : les horaires GitHub Actions sont en UTC ; gérer le passage heure d'été / heure d'hiver. Garde-fou : un passage PC planifié après 18h sans passage GitHub du jour est reporté de 30 min, 2 fois au plus (ne concerne plus que le mercredi 22h00). Calendrier changé par Alexis le 05/12/2026.

Détection d'un PC muet (05/12) : `pipeline/config/pc_horaires.json` reprend les horaires ci-dessus (test de cohérence avec les scripts Windows) ; `docs/etat_pc.md` signale « Muet » quand un passage attendu (+ 60 min de tolérance) n'a donné aucun signe (renfort : après 2 passages manqués), avec l'heure du dernier signe (Paris) et la commande à lancer. Toute modification d'horaire = changer `installer_taches.ps1` / `installer_reseau.ps1` ET ce JSON.
