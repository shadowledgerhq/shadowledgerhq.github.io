# Tableau de bord — mis à jour le 2026-12-31 (UTC)

Colonne « Début » = base figée du 17/12 (référence : semaine 10/12 gelée). « Aujourd'hui » = semaine 2026-12-31 en cours. Aucun maquillage : « = aucun progrès » ou « ▼ pire » sont affichés tels quels ; la barre « sûr » n'est jamais assouplie.

| Indicateur | Début (17/12) | Aujourd'hui | Tendance |
|---|---|---|---|
| Vidéos sûres GB (%) | 42.1 % (8/19) | 0.0 % (0/1) | ▼ pire (-42.1) |
| Vidéos sûres POC (%) | 0.0 % (0/4) | — (semaine 17/12 : aucune ligne classée) | — pas de donnée comparable |
| Vidéos sûres BOT (%) | — (aucune ligne) | 75.0 % (3/4) | — pas de donnée comparable |
| File en cours (« en_cours », semaines ≥ 10/12) | 24 | 44 | ▼ pire (+20) |
| Délai médian publication → lecture (jours, vidéos terminées) | 1.0 | 1.0 | = aucun progrès |
| Vidéos lues par jour (3 PC, dernier jour complet UTC) | 3 | 14 (2026-12-30) | ▲ mieux (+11) |
| Passages avec blocage anti-bot (dernier jour complet UTC) | 6 | 2 (2026-12-30) | ▲ mieux (-4) |
| Builds GB complets / lignes (sem. 10/12 vs sem. courante) | 0 / 20 | — (aucun build cette semaine) | — pas de donnée comparable |
| Tests pytest (échecs) | 1 | 0 | ▲ mieux (-1) |

## Par PC (UTC)

| PC | Passages | Vidéos lues | Passages anti-bot |
|---|---|---|---|
| pc-perso (2026-12-30) | 6 | 3 | 0 |
| pc-lycee (2026-12-30) | 16 | 4 | 1 |
| pc-boulot (2026-12-30) | 13 | 7 | 1 |
| pc-perso (2026-12-31) | 3 | 0 | 0 |
| pc-lycee (2026-12-31) | 0 | 0 | 0 |
| pc-boulot (2026-12-31) | 1 | 3 | 0 |

## Historique des taux « sûr » (référence)

- Semaine 03/12 : GB 6/15, POC 0/3, BOT 0/1
- Semaine 10/12 (gelée) : GB 8/19, POC 0/4, BOT : aucune ligne

## Limites de mesure

- Journal des passages PC commencé le 2026-12-04 (clone git court) : les lectures/jour d'avant ne sont pas reconstituables.
- Délai = date de fin (`pc.date` ou `updated_at`) − date de publication, en jours entiers ; vidéos « termine » des semaines ≥ 10/12.
- Tests : base 17/12 mesurée en session cloud (900 passés après correction de test_subprocess_utf8 ; le contrôle de 08h35 en voyait 2, autres tests). Valeur donnée par `--tests` (le contrôle du jeudi lance pytest), sinon reprise de la dernière mesure.
- Jours à faible activité (PC perso éteint jusqu'au 18/12) : à lire en tenant compte du réseau de PC.
