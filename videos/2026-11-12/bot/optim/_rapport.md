# Optimisation BOT 2026-11-12 — non_calibre

Moteur : `pipeline/optim/` (simulateur calibré, faisceau, recuit, Monte Carlo ; tests `test_optim.py`). Aucun chrono n'est garanti : seulement des écarts à la run de base.

## Pourquoi aucune variante n'est publiée

- Bi5TrN5d1_E : 8/13 événements de chasseur « inconnu », 13 sans `skill_id` : la rotation ne peut pas être rejouée
- Lt84IhMjBvM : 15/23 événements de chasseur « inconnu », 23 sans `skill_id` : la rotation ne peut pas être rejouée
- YSJFLd_OXww : 7/10 événements de chasseur « inconnu », 10 sans `skill_id` : la rotation ne peut pas être rejouée
- a-923ClD9Rc : 7/8 événements de chasseur « inconnu », 8 sans `skill_id` : la rotation ne peut pas être rejouée
- wJ9CwjKwyco : 8/12 événements de chasseur « inconnu », 12 sans `skill_id` : la rotation ne peut pas être rejouée
- znpyCNWml3I : 6/7 événements de chasseur « inconnu », 7 sans `skill_id` : la rotation ne peut pas être rejouée
- temps de phase (écran Results) non versionnés dans un fichier lisible par `optim` : calibration impossible tant qu'ils ne sont pas relevés (rotation `phases`)
- relevé d'animation (`anim_end`, `break_t`, `invuln`, SPEC_OPTIM §2) pas encore fait : durées d'animation en `hypothese` (plage 0,5-2 s)

## Leviers (36)

variable : 20 · fixe : 8 · exclu : 8 (`pipeline/config/optim.json`).

## Non exploré / non modélisé

- Buffs, Bris, surcharge et ombres ne sont pas extraits des textes de `data/db/` : seuls dégâts, recharges et PM le sont (`donnees.actions_chasseur`).
- Équipes (SPEC §4.1) : l'énumération des 200 équipes n'est pas codée (dépend de l'extraction des buffs).
