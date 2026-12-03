# Optimisation BOT — semaine 2026-11-12 (SPEC_OPTIM v2)

> **MODÈLE NON FIDÈLE** : la base rejouée au plus tôt finit en 12.676 s, soit 65% du chrono réel (19.517 s, seuil 80 %). Aucun Δ absolu (contre la run réelle) ne doit être repris ; seuls les Δ relatifs sont lisibles.

**Base** : 홀맨 (YSJFLd_OXww), 19.517 s, phases [9.373, 5.142, 5.002]. Calibration : écarts par phase [-0.0, 0.0, 0.0] → acceptée. PV calibrés (unités du modèle) : [718.884, 738.314, 600.411].
- skill_1 à 2.912 s alors que SJW est actif : relais implicite vers son-kihoon
- 3 instant(s) sur 10 interpolé(s) depuis le temps vidéo

## Validation croisée (mêmes PV)
- Rui (Lt84IhMjBvM) : non évaluable (relevé sans temps de jeu (t_game) : rejeu impossible)
- X SLA (wJ9CwjKwyco) : réel 19.926 s, simulé 18.926 s, erreur -1.000 s

**Tous les résultats sont « à vérifier »** : base rejetée, validation non évaluable ou erreur > 0,15 s. Les Δ contre la run réelle mesurent surtout l'écart entre le modèle et le jeu ; les Δ relatifs (même modèle, même effort de recherche, seule l'équipe ou une option change) sont plus fiables.

## Variantes (Monte Carlo : 500 tirages, graine 20261203)

| # | Genre | Équipe / levier | Chrono simulé | Δ | Δ médian | 5-95 % | Δ < 0 dans ≥ 95 % des tirages | Référence |
|---|---|---|---|---|---|---|---|---|
| 1 | base_au_plus_tot | son-kihoon, sian-halat, isla-wright | 12.676 | -6.84 s | -2.55 s | -6.44 / +1.52 | non | run réelle (19.517 s) |
| 2 | equipe+rotation | charlotte, sian-halat, son-kihoon | 6.434 | -13.08 s | -7.52 s | -12.06 / -1.62 | oui | run réelle (19.517 s) |
| 3 | equipe+rotation | son-kihoon, sian-halat, isla-wright | 6.617 | -12.90 s | -6.45 s | -11.67 / -0.34 | oui | run réelle (19.517 s) |
| 4 | equipe+rotation | son-kihoon, sian-halat, thalia-de-rossi [équipe demandée] (sorti après la semaine : thalia-de-rossi) | 6.643 | -12.87 s | -7.39 s | -11.91 / -1.46 | oui | run réelle (19.517 s) |
| 5 | equipe+rotation | charlotte, harper, sian-halat | 8.13 | -11.39 s | -7.76 s | -11.07 / -4.06 | oui | run réelle (19.517 s) |
| 6 | equipe+rotation | lim-tae-gyu, sian-halat, thalia-de-rossi (sorti après la semaine : thalia-de-rossi) | 8.133 | -11.38 s | -7.21 s | -10.59 / -3.13 | oui | run réelle (19.517 s) |
| 7 | equipe+rotation | charlotte, lim-tae-gyu, sian-halat | 8.207 | -11.31 s | -6.65 s | -10.85 / -2.02 | oui | run réelle (19.517 s) |
| 8 | equipe+rotation | charlotte, hwang-dongsuk, sian-halat | 8.332 | -11.19 s | -5.06 s | -9.69 / -0.54 | oui | run réelle (19.517 s) |
| 9 | levier | sets-roles = chair-sur-briseur | 8.638 | +2.02 s | +2.28 s | +0.56 / +5.49 | non | équipe de base optimisée |
| 10 | levier | sets-roles = arrogance-sur-sjw | 13.086 | +6.47 s | +4.05 s | +0.26 / +9.38 | non | équipe de base optimisée |
| 11 | levier | ombre-chef = beru | 6.774 | +0.16 s | +0.08 s | -0.03 / +0.62 | non | équipe de base optimisée |
| 12 | levier | ombre-chef = bigrock | 7.0 | +0.38 s | +0.18 s | +0.00 / +0.73 | non | équipe de base optimisée |
| 13 | levier | ombre-chef = blades | 6.577 | -0.04 s | -0.14 s | -0.68 / -0.03 | oui | équipe de base optimisée |
| 14 | levier | ombre-chef = brute | 7.041 | +0.42 s | +0.26 s | +0.01 / +1.34 | non | équipe de base optimisée |
| 15 | levier | ombre-chef = cerbie | 6.826 | +0.21 s | +0.11 s | +0.00 / +0.76 | non | équipe de base optimisée |
| 16 | levier | ombre-chef = igris | 6.634 | +0.02 s | -0.01 s | -0.40 / +0.17 | non | équipe de base optimisée |
| 17 | levier | ombre-chef = iron | 7.041 | +0.42 s | +0.26 s | +0.01 / +1.34 | non | équipe de base optimisée |
| 18 | levier | ombre-chef = jima | 6.644 | +0.03 s | -0.00 s | -0.26 / +0.10 | non | équipe de base optimisée |
| 19 | levier | ombre-chef = kaisel | 6.62 | +0.00 s | +0.00 s | -0.09 / +0.31 | non | équipe de base optimisée |
| 20 | levier | ombre-chef = skull | 7.041 | +0.42 s | +0.26 s | +0.01 / +1.34 | non | équipe de base optimisée |
| 21 | levier | ombre-chef = tank | 7.041 | +0.42 s | +0.26 s | +0.01 / +1.34 | non | équipe de base optimisée |
| 22 | levier | ombre-chef = tusk | 7.041 | +0.42 s | +0.26 s | +0.01 / +1.33 | non | équipe de base optimisée |
| 23 | levier | ombre-chef = uros | 6.7 | +0.08 s | -0.00 s | -0.05 / +0.37 | non | équipe de base optimisée |
| 24 | levier | remanent = sans | 10.342 | +3.73 s | +2.46 s | -0.67 / +6.55 | non | équipe de base optimisée |
| 25 | levier | vitesse-gemmes = 10 | 6.756 | +0.14 s | -0.87 s | -1.52 / -0.35 | oui | équipe de base optimisée |
| 26 | equipe_relatif | charlotte, sian-halat, son-kihoon | 6.434 | -0.18 s | -0.51 s | -3.05 / +0.41 | non | équipe de base optimisée |
| 27 | equipe_relatif | son-kihoon, sian-halat, thalia-de-rossi [équipe demandée] (sorti après la semaine : thalia-de-rossi) | 6.643 | +0.03 s | -0.33 s | -3.25 / +0.18 | non | équipe de base optimisée |
| 28 | equipe_relatif | charlotte, harper, sian-halat | 8.13 | +1.51 s | -0.82 s | -6.08 / +3.03 | non | équipe de base optimisée |
| 29 | equipe_relatif | lim-tae-gyu, sian-halat, thalia-de-rossi (sorti après la semaine : thalia-de-rossi) | 8.133 | +1.52 s | +0.09 s | -5.38 / +2.83 | non | équipe de base optimisée |
| 30 | equipe_relatif | charlotte, lim-tae-gyu, sian-halat | 8.207 | +1.59 s | +0.03 s | -4.46 / +3.55 | non | équipe de base optimisée |
| 31 | equipe_relatif | charlotte, hwang-dongsuk, sian-halat | 8.332 | +1.72 s | +1.46 s | -4.06 / +6.26 | non | équipe de base optimisée |

## Leviers classés (effet isolé, base de `tc_pistes`)
- vitesse-gemmes = 10 : -0.87 s (Δ < 0 dans ≥ 95 % des tirages)
- ombre-chef = blades : -0.14 s (Δ < 0 dans ≥ 95 % des tirages)
- ombre-chef = igris : -0.01 s
- ombre-chef = jima : -0.00 s
- ombre-chef = uros : -0.00 s
- ombre-chef = kaisel : +0.00 s
- ombre-chef = beru : +0.08 s
- ombre-chef = cerbie : +0.11 s
- ombre-chef = bigrock : +0.18 s
- ombre-chef = tusk : +0.26 s
- ombre-chef = brute : +0.26 s
- ombre-chef = iron : +0.26 s
- ombre-chef = skull : +0.26 s
- ombre-chef = tank : +0.26 s
- sets-roles = chair-sur-briseur : +2.28 s

## Leviers non explorés ou fixes
- regles-bot (A) : fixe — game_rules.json battlefield-of-time-mode ; note Netmarble 02/07/2026
- statues-potions (A) : exclu — note Netmarble 02/07/2026 : sans effet en BOT
- fighting-spirit (A) : exclu — actif à 40 s, combat de 19,5 s
- puissance-recommandee (A) : exclu — note Netmarble 17/09/2026
- avancement-a10 (B) : fixe — hunters.json advancement : compte max A10, multiplicateurs au maximum de leur plage
- armes-sjw (B) : non_modelise — weapons.json : passifs en texte libre, à structurer
- noyaux (C) : non_modelise — cores.json : effets en texte libre (taux crit. compris dans l'hypothèse crit_taux)
- benedictions (C) : non_modelise — blessings.json (60) : effets en texte libre, à structurer
- runes-sjw (C) : non_modelise — sjw_skills.json : compétences de la base non lues (ids null), hypothèse de rang max
- stats (C) : fixe — cibles compte max, ± 10 % au Monte Carlo
- patchs (F) : fixe — patches.json ; valeurs après patch utilisées quand la base les donne (ombres)
- hors-bot (G) : exclu — subjugation_support, proof_modifiers, mode_rewards, rates : autres modes

## Limites
- Exploration guidée, pas exhaustive : équipes triées puis 5 détaillées, faisceau 500, recuit sur 20 séquences.
- Décalages de timing seulement positifs : chaque action part déjà au plus tôt.
- PM, esquives, position du boss, sous-boss et cinématiques (chrono en pause) non modélisés ; animations, Bris et surcharge = hypothèses avec plage.
- Relevé d'animation (SPEC §2) pas encore fait : à ajouter au relevé de rotation sur le PC.
- 200 équipe(s) candidates (1 Briseur requis, tri statique)
