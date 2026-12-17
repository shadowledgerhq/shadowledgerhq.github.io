# Tableau de bord — mis à jour le 2026-12-17 (UTC)

Colonne « Début » = base figée du 17/12 (référence : semaine 10/12 gelée). « Aujourd'hui » = semaine 2026-12-17 en cours. Aucun maquillage : « = aucun progrès » ou « ▼ pire » sont affichés tels quels ; la barre « sûr » n'est jamais assouplie.

| Indicateur | Début (17/12) | Aujourd'hui | Tendance |
|---|---|---|---|
| Vidéos sûres GB (%) | 42.1 % (8/19) | — (semaine 17/12 : aucune ligne classée) | — pas de donnée comparable |
| Vidéos sûres POC (%) | 0.0 % (0/4) | — (semaine 17/12 : aucune ligne classée) | — pas de donnée comparable |
| Vidéos sûres BOT (%) | — (aucune ligne) | — (semaine 17/12 : aucune ligne classée) | — pas de donnée comparable |
| File en cours (« en_cours », semaines ≥ 10/12) | 24 | 24 | = aucun progrès |
| Délai médian publication → lecture (jours, vidéos terminées) | 1.0 | 1.0 | = aucun progrès |
| Vidéos lues par jour (3 PC, dernier jour complet UTC) | 3 | 3 (2026-12-16) | = aucun progrès |
| Passages avec blocage anti-bot (dernier jour complet UTC) | 6 | 6 (2026-12-16) | = aucun progrès |
| Builds GB complets / lignes (sem. 10/12 vs sem. courante) | 0 / 20 | — (aucun build cette semaine) | — pas de donnée comparable |
| Tests pytest (échecs) | 1 | 1 | = aucun progrès |

## Par PC (UTC)

| PC | Passages | Vidéos lues | Passages anti-bot |
|---|---|---|---|
| pc-perso (2026-12-16) | 0 | 0 | 0 |
| pc-lycee (2026-12-16) | 4 | 2 | 4 |
| pc-boulot (2026-12-16) | 2 | 1 | 2 |
| pc-perso (2026-12-17) | 0 | 0 | 0 |
| pc-lycee (2026-12-17) | 1 | 0 | 1 |
| pc-boulot (2026-12-17) | 1 | 0 | 1 |

## Historique des taux « sûr » (référence)

- Semaine 03/12 : GB 6/15, POC 0/3, BOT 0/1
- Semaine 10/12 (gelée) : GB 8/19, POC 0/4, BOT : aucune ligne

## Limites de mesure

- Journal des passages PC commencé le 2026-12-11 (clone git court) : les lectures/jour d'avant ne sont pas reconstituables.
- Délai = date de fin (`pc.date` ou `updated_at`) − date de publication, en jours entiers ; vidéos « termine » des semaines ≥ 10/12.
- Tests : base 17/12 mesurée en session cloud (899 passés, 1 échec : test_subprocess_utf8 ; le contrôle de 08h35 en voyait 2, autres tests). Valeur donnée par `--tests` (le contrôle du jeudi lance pytest), sinon reprise de la dernière mesure.
- Jours à faible activité (PC perso éteint jusqu'au 18/12) : à lire en tenant compte du réseau de PC.
