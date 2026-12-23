# Tableau de bord — mis à jour le 2026-12-23 (UTC)

Colonne « Début » = base figée du 17/12 (référence : semaine 10/12 gelée). « Aujourd'hui » = semaine 2026-12-17 en cours. Aucun maquillage : « = aucun progrès » ou « ▼ pire » sont affichés tels quels ; la barre « sûr » n'est jamais assouplie.

| Indicateur | Début (17/12) | Aujourd'hui | Tendance |
|---|---|---|---|
| Vidéos sûres GB (%) | 42.1 % (8/19) | 92.9 % (13/14) | ▲ mieux (+50.8) |
| Vidéos sûres POC (%) | 0.0 % (0/4) | 66.7 % (2/3) | ▲ mieux (+66.7) |
| Vidéos sûres BOT (%) | — (aucune ligne) | 84.2 % (16/19) | — pas de donnée comparable |
| File en cours (« en_cours », semaines ≥ 10/12) | 24 | 86 | ▼ pire (+62) |
| Délai médian publication → lecture (jours, vidéos terminées) | 1.0 | 1 | = aucun progrès |
| Vidéos lues par jour (3 PC, dernier jour complet UTC) | 3 | 32 (2026-12-22) | ▲ mieux (+29) |
| Passages avec blocage anti-bot (dernier jour complet UTC) | 6 | 2 (2026-12-22) | ▲ mieux (-4) |
| Builds GB complets / lignes (sem. 10/12 vs sem. courante) | 0 / 20 | 0 / 20 | = aucun progrès |
| Tests pytest (échecs) | 1 | 1 | = aucun progrès |

## Par PC (UTC)

| PC | Passages | Vidéos lues | Passages anti-bot |
|---|---|---|---|
| pc-perso (2026-12-22) | 4 | 4 | 0 |
| pc-lycee (2026-12-22) | 9 | 7 | 1 |
| pc-boulot (2026-12-22) | 10 | 21 | 1 |
| pc-perso (2026-12-23) | 1 | 1 | 0 |
| pc-lycee (2026-12-23) | 0 | 0 | 0 |
| pc-boulot (2026-12-23) | 2 | 2 | 0 |

## Historique des taux « sûr » (référence)

- Semaine 03/12 : GB 6/15, POC 0/3, BOT 0/1
- Semaine 10/12 (gelée) : GB 8/19, POC 0/4, BOT : aucune ligne

## Limites de mesure

- Journal des passages PC commencé le 2026-12-04 (clone git court) : les lectures/jour d'avant ne sont pas reconstituables.
- Délai = date de fin (`pc.date` ou `updated_at`) − date de publication, en jours entiers ; vidéos « termine » des semaines ≥ 10/12.
- Tests : base 17/12 mesurée en session cloud (900 passés après correction de test_subprocess_utf8 ; le contrôle de 08h35 en voyait 2, autres tests). Valeur donnée par `--tests` (le contrôle du jeudi lance pytest), sinon reprise de la dernière mesure.
- Jours à faible activité (PC perso éteint jusqu'au 18/12) : à lire en tenant compte du réseau de PC.
