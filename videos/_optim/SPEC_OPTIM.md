# SPEC_OPTIM v1 — Améliorer la meilleure run (BOT d'abord)

Rédigée par Theorycraft le 03/12/2026, à coder par Code (`pipeline/optim/`, Python stdlib + numpy si besoin, hors de Claude). Demande d'Alexis du 03/12 : « trouver le meilleur moyen d'améliorer la meilleure run existante : toutes les combinaisons, rotations et timings possibles ».

## 0. Principe et honnêteté
Personne ne publie la formule de dégâts ni les PV des boss. On ne peut donc pas « prédire » un chrono absolu. On construit un **simulateur calibré** : il rejoue la meilleure run observée, on règle les inconnues pour qu'il retrouve ses temps de phase, puis on compare des variantes **à cette base**. Le résultat est un **écart estimé** (Δ s) par rapport à la run réelle, jamais un chrono garanti.
Chaque valeur porte une étiquette : `source` (lue dans `data/db/`, slagate.com, une vidéo), `mesure` (relevée par le pipeline dans une vidéo), `calibre` (réglée pour coller à la run), `hypothese` (choisie, avec sa plage). Une variante n'est dite **robuste** que si elle reste meilleure que la base sur toute la plage des hypothèses (§5).

## 1. Entrées
| Donnée | Étiquette | Où |
|---|---|---|
| Multiplicateurs des compétences (% Attaque / PV / Défense), délais de recharge, coût en PM, effets (Bris, surcharge, buffs, durées) | source | `data/db/hunters.json`, `sjw_skills.json`, `shadows.json`, `weapons.json`, `artifact_sets.json`, `cores.json`, `blessings.json`, `remnant_powers.json` |
| Stats cibles « compte max » (taux crit., dégâts crit., pénétration, hausse des dégâts) par chasseur | source | slagate.com/en/builds/<id> (date de la page) ; à copier dans `pipeline/config/optim.json` |
| Composition et sets de la run de base | mesure (build) | `data/builds/<semaine>/<mode>/` |
| Instants des actions (compétence, QTE, ultime, changement de chasseur) | mesure | `data/rotations/<semaine>/<mode>/<id>.json` |
| Temps de phase | mesure | écran Results (`_rapport.md` des rotations) |
| Durée d'animation de chaque action (pendant laquelle on ne peut rien lancer d'autre) | mesure, sinon hypothèse | nouveau relevé (§2) ; à défaut plage 0,5-2,0 s |
| PV du boss par phase, défense du boss | calibre | §3 |
| Formule de dégâts | hypothese | §3 (forme multiplicative standard, documentée comme telle) |

## 2. Relevé à ajouter (gratuit, sur le PC)
Étendre le relevé de rotation (SPEC_ROTATION) pour mesurer, sur les runs du top 3 à 30 i/s : début et fin d'animation de chaque action (fin = première image où une autre action devient possible, ou barre de compétence de nouveau active), instants de Bris (jauge de Bris vide), fenêtres d'invulnérabilité du boss (changement de phase, cinématique). Sortie : champs `anim_end`, `break_t`, `invuln` dans le JSON de rotation. Tant que ce n'est pas relevé : `hypothese` avec plage.

## 3. Modèle de combat
- Pas de temps 1/30 s. État : chasseur actif, recharges, PM, jauge d'ultime, buffs actifs (valeur, fin), zone au sol (Son Kihoon) supposée toujours atteinte (hypothèse, signalée), jauge de Bris, phase et PV restants.
- Dégâts d'un coup = base (stat × %) × (1 + Σ hausse des dégâts) × (1 + Σ bonus de catégorie : compétence de base, ultime, surcharge, faiblesse élémentaire) × facteur critique moyen (1 + taux × dégâts crit.) × facteur défense (pénétration) × multiplicateur de Bris si boss brisé. **Forme hypothétique** : groupes additifs à l'intérieur, multiplicatifs entre eux ; chaque groupe vient du texte des effets.
- Calibration : rejouer la run de base (actions aux instants mesurés) ; régler PV de phase 1, 2, 3 (et un facteur d'échelle global) pour retrouver 9,373 / 5,142 / 5,002 s (홀맨, S20-4). Écart toléré ≤ 0,05 s par phase, sinon la base est rejetée et le rapport le dit.
- Validation croisée : avec les mêmes PV, rejouer une 2e run (Rui, 19,754) ; noter l'erreur. Si l'erreur dépasse 0,15 s, tous les résultats passent « à vérifier ».

## 4. Espace exploré
1. **Équipe** : tous les chasseurs de `hunters.json` sortis avant la semaine, de l'élément autorisé (`data/rules/<semaine>.json`), 1 Briseur requis (Bris), sets selon la classe (§ porteur type), ombres et rémanent de la base ou leurs alternatives en base. Filtre : au plus 200 équipes, triées par un score statique (somme des buffs couvrant le combat).
2. **Rotation** : séquence d'actions sous contraintes (recharges, PM, jauge d'ultime, conditions de QTE, animation). Recherche par faisceau (largeur 500) puis recuit simulé sur les 20 meilleures, graine fixe (résultats reproductibles).
3. **Timings** : décalage de chaque action de buff (soutien, changement de chasseur, 1re surcharge) de −2 à +2 s par pas de 0,1 s autour de la meilleure séquence.
Ce n'est pas « tout » au sens strict (trop de combinaisons) : c'est une exploration guidée, dont les limites sont écrites dans le rapport.

## 5. Robustesse (Monte Carlo)
Tirer 500 jeux d'hypothèses dans leurs plages (animations, forme de la formule ±, zone toujours atteinte ou non, stats ±10 %), recalibrer à chaque tirage, recalculer le Δ de chaque variante. Une variante est **robuste** si Δ < 0 dans ≥ 95 % des tirages ; on publie la médiane et l'intervalle 5-95 %.

## 6. Sorties
`videos/<semaine>/<mode>/optim/` : `resultats.json` (variantes classées : équipe, séquence, timings, Δ médian, intervalle, robuste oui/non, étiquette de chaque entrée utilisée) et `_rapport.md` (base, calibration, validation croisée, top 10 des variantes, ce qui n'a pas pu être exploré). Theorycraft en tire les scènes `tc_team` (gain = Δ médian avec son intervalle, étiquette ESTIMATION) et `tc_pistes`.

## 7. Tests
Run fictive à 3 phases dont on connaît la formule (cas jouet) : le simulateur doit retrouver la meilleure rotation connue et un Δ exact ; calibration qui retrouve les temps de phase ; graine fixe → même `resultats.json`.
