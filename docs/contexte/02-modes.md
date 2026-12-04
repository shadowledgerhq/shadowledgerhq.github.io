# Contexte SLA — 02 Modes suivis (§3)

## 3. Les modes suivis (POC, BOT, GB)

| Mode | Nom complet | Critère de classement | Runs |
| --- | --- | --- | --- |
| POC | Power Of Calamity | **Depuis la refonte du 19/11/2026** : paliers ; Rank Score = 1 000 000 × (palier − 1 + progression), les 2 équipes partageant les PV du boss (le score cumule les deux) ; **ordre du classement (28/11/2026, décision d'Alexis)** : palier atteint, puis Goal Progress, puis Rank Score ; égalité sur les trois = ex aequo ; score d'une équipe = son Total Contribution (dégâts de l'équipe, affiché, jamais un critère) ; plus d'élément imposé (`docs/SPEC_ETAPE1.md` §9). Avant le 19/11 : dégâts max, total = meilleure run de l'équipe 1 + meilleure run de l'équipe 2 | Depuis le 19/11 : 1 (meilleur Rank Score de la semaine) ; avant : 2 (une par équipe) |
| BOT | Battlefield Of Time | Chrono le plus court, **un seul classement par semaine** (le mode Challenge a été retiré du jeu en mai 2026, source forum Netmarble). Saison = 4 semaines de jeu (1 boss par semaine) + 1 semaine de calcul sans classement | 1 |
| GB | Guild Boss | Rage Count (RC) le plus élevé. **Seules les runs filmées (écran Results) comptent.** Une run = un groupe (6 chasseurs, équipes A + B, + SJW) : total = meilleure run filmée de chaque groupe (toutes vidéos de la semaine). Égalité de RC : départage par la somme des dégâts. Le *Personal Record* sert seulement à identifier le groupe ; il ne classe jamais une run non filmée | 2 (une par groupe) |
| HOTM | Hall Of The Monarchs | **Arrêté définitivement le 28/11/2026** (§2). Ancienne règle, pour les archives : points, un classement par porte | — |

- Reset de tous les modes : **jeudi 01h00, heure de Paris**.
- Une **semaine** est identifiée par la date du jeudi où elle commence (ex. `2026-11-12`).
- BOT, cycle de saison (dates **calculées**, à vérifier sur les vidéos) : S20 a commencé le 22/10/2026 ; semaine de calcul le 19/11/2026 ; S21 le 26/11/2026. Le titre `S<n>-<w>` (saison n, semaine w) sert de contrôle de semaine.
- Rythme des boss (SPEC_ETAPE1 v24 §4.5, sources Netmarble via dotgg.gg, **à vérifier sur les données**) : BOT change chaque jeudi ; POC à chaque saison ; GB à la mise à jour régulière suivante (attributs variables changés chaque semaine).
- Éléments autorisés (ombres, successeur, Sung Jin Woo, compétences, bénédictions) : ils peuvent changer chaque semaine. Ils sont **déduits des écrans par le pipeline** et enregistrés dans `data/rules/<semaine>.json`, un bloc par classement (`poc`, `bot`, `gb`), avec source et date : `true` dès qu'une run sûre montre l'élément ; `false` seulement si au moins 5 runs sûres de 5 chaînes le montrent absent ; sinon `null` (= inconnu, jamais « interdit »).
