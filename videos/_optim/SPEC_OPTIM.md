# SPEC_OPTIM v2 — Améliorer la meilleure run (BOT d'abord)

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

## 1 bis. Inventaire de tous les leviers (v2, 03/12/2026, revue complète de `data/db/`)
Demande d'Alexis : « tout prendre en compte ». Chaque levier est soit **variable** (le simulateur l'explore), soit **fixe** (pris de la run de base ou du compte max), soit **exclu** (sans effet en BOT, avec la source). Le simulateur lit la liste dans `pipeline/config/optim.json` ; ajouter une entrée de la base = ajouter un levier, sans changer le code.

**A. Règles du mode BOT** (`game_rules.json` « battlefield-of-time-mode » ; note Netmarble du 02/07/2026, forum 14/107225)
| Levier | Statut | Effet sur le modèle |
|---|---|---|
| Boss beaucoup plus vulnérable en état de Bris | **variable, prioritaire** | multiplicateur de Bris (calibré) ; aligner le burst (ultimes, rémanent, Kamish) sur la fenêtre de Bris |
| Animations comptées dans le chrono | fixe (mesure §2) | chaque action coûte sa durée d'animation |
| Chrono en pause pendant la cinématique d'arrivée du boss suivant (après un sous-boss) | fixe | soustraire ces durées ; une action lancée juste avant ne « perd » rien |
| Niveau des alliés et monstres ramené à 150, « système d'équilibrage propre » | hypothèse | quelles stats sont ramenées n'est pas publié : plage dans le Monte Carlo |
| Dégâts critiques de base des alliés augmentés | hypothèse | valeur non publiée : plage |
| Statues et potions de guilde sans effet | **exclu** | `statues.json` ignoré en BOT |
| [Fighting Spirit] actif à 40 s | **exclu** si run < 40 s | sans effet sur un combat de 19,5 s |
| Puissance recommandée sans effet sur les dégâts (note du 17/09/2026) | exclu | — |
| Règles de la semaine (SJW, compétences, bénédictions, ombres, successeur autorisés) | fixe | `data/rules/<semaine>.json` |
| Classement par groupe depuis le 22/10/2026 | sans effet sur le chrono | — |

**B. Équipe**
| Levier | Base | Statut |
|---|---|---|
| 3 chasseurs (élément, classe, multiplicateurs, recharges, coûts en PM, conditions de QTE, passifs) | `hunters.json` (67) | variable |
| Niveau d'avancement A0-A10 des chasseurs et de leur arme exclusive | `hunters.json` `advancement`, `weapons.json` (61 armes de chasseur) | fixe : A10 (compte max) |
| 2 armes de SJW (passifs, éléments) | `weapons.json` (57) | variable |
| Successeur ou pouvoir rémanent (1 utilisation, délai de 5 s avant le coup pour Rockpasa) | `successors.json` (3), `remnant_powers.json` (4) | variable ; placer le coup dans une fenêtre de Bris |
| Ombres : 3 emplacements ; la **1re donne son effet de chef à toute l'équipe** (Beste : pénétration de défense ; Uros : Ténèbres +5 % ; Kaisel : ultime ; Tusk : attaque principale +20 %…) | `shadows.json` (15, `leader_skill_by_rank`) | variable (chef et compétences) |

**C. Équipement**
| Levier | Base | Statut |
|---|---|---|
| Sets d'artefacts 8 pièces ou 4+4, et stat principale de chaque pièce | `artifact_sets.json` (40, paliers 2/4/8, `main_stat_options`) | variable |
| Noyaux (esprit, corps, âme : effet unique + stats) | `cores.json` (19) | variable |
| Gemmes (15 stats bonus, dont **Vitesse %**, réduction du coût en PM, pénétration) | `gems.json` | variable dans la limite des emplacements (`slots_per_color`) ; effet de la Vitesse : hypothèse (vitesse d'animation ?) |
| Bénédictions de SJW (37 offensives : Vitesse éclair, Barrage d'ouverture, Tueur de boss, Rapidité…, 22 de survie) | `blessings.json` (60) | variable (8 emplacements) |
| Compétences de SJW et runes (22 compétences, 83 runes ; 2 compétences, ultime, 3 QTE) | `sjw_skills.json` (105) | variable |
| Stats (taux et dégâts critiques, pénétration, hausse des dégâts, **réduction de recharge**, PM, précision) | `stats.json` (16) ; cibles slagate | fixe (cibles compte max), plage ±10 % |

**D. Mécaniques de combat** (textes des compétences et des sets)
Bris (jauge, puissance de Bris faible à tout-puissante, durée de l'état), surcharge et accumulation élémentaire (faible à forte), faiblesse élémentaire du boss, QTE (conditions : esquive extrême, attaque principale, ultime, [Stun]/[Blind], compétence d'ombre), jauge d'ultime, gestion des PM, changement de chasseur (déclenche Chair noble [Glory]), zones au sol (Son Kihoon) et position du boss, cumul des buffs (même groupe = addition, groupes différents = multiplication : hypothèse), durées et délais de réactivation (§ theorycraft BOT 26/11 §4). Toutes **variables** via la rotation.

**E. Rotation et timings** : ordre des actions, instant de chaque buff, alignement sur le Bris, phases et cinématiques, sous-boss et monstres (si présents), esquives qui ouvrent un QTE. **Variables** (§4).

**F. Évolution du jeu** : `patches.json` et `balance_history[]` de chaque objet. Toute valeur changée après la semaine de la run est appliquée à la variante (on optimise pour la version actuelle) et signalée.

**G. Hors BOT** (dans la base mais sans effet ici) : `subjugation_support.json` (POC), `proof_modifiers.json` (HOTM), `mode_rewards.json`, `rates.json`. Ils serviront aux modules POC et GB.

Sorties en plus (§6) : pour chaque levier variable, l'**effet isolé** sur le chrono (Δ médian quand seul ce levier change) : la liste des leviers classés du plus au moins utile est la base de la scène `tc_pistes`.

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

## 8. Modes POC et GB (ajout du 03/12/2026, à coder quand les relevés existent)
Fiches : `videos/2026-12-03/gb/theorycraft.md`, `videos/2026-12-03/poc/theorycraft.md`.
- **Objectif** : maximiser les dégâts (GB) ou les PV retirés (POC) en temps fixe, au lieu de minimiser un chrono. Paramètre `objectif: "chrono" | "degats_temps_fixe"` et `duree_combat` (hypothèse avec plage tant que non mesurée : GB 150-200 s, POC 90-150 s).
- **Sortie** : GB → Δ RC via la conversion mesurée sur les Results (≈ +5,5 % de dégâts = +1 RC autour de 190-203 RC, Dargo, 26/11 ; à recalculer chaque semaine depuis `data/runs/<semaine>/gb.json`, champ `damage`). POC → Δ progression (% de palier) ; le Rank Score suit.
- **GB** : seul SJW est piloté ; les 6 chasseurs sont des IA. Règles (guide p. 138) : pas de QTE ni de soutien des chasseurs (toute entrée `support` exclue en GB), passifs d'équipe limités à l'équipe A ou B, zones pour tous ; cumul « par allié sans plafond » des effets marqués « In Guild Boss mode » dans `hunters.json`. Les actions des IA : hypothèse « lancée dès que prête » avec une plage de retard (0-3 s), à remplacer par le relevé.
- **POC** : 2 équipes en série sur des PV communs ; tous les éléments en faiblesse (bonus de faiblesse toujours actifs) ; soutien de conquête de la semaine en entrée.
- **Calibration** : comme §3, mais sur les dégâts lus (GB : `damage` de Results ; POC : Total Contribution) au lieu des temps de phase.
- **Préalable** : relevé des actions avec chasseurs identifiés (SPEC_ROTATION, PC) et un build lu par mode. Sans eux, ne pas lancer : le rapport dirait seulement les hypothèses.
