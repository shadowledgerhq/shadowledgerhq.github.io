# Script et storyboard — GB 2026-12-03 (Dargo, la Corne de la mer azur) — essai-interne

Généré depuis `video.json` (source unique ; ne pas modifier ce fichier à la main). Sans voix : la narration s'affiche en sous-titres.

## 1. liste — 0-0 s (3 s, type `liste`, vertical seulement)

**Storyboard** : Ouverture verticale : liste annoncée dès la 1re seconde.

Lignes de la liste :

1. Le classement de la semaine / *This week's ranking*
2. Pourquoi 17 RC font ×2,6 de dégâts (à vérifier) / *Why 17 RC means 2.6× damage (to be checked)*
3. Le groupe de référence / *The reference group*
4. Ce que le GB change aux soutiens (théorie) / *What GB changes for supports (theory)*

## 2. intro — 0-2 s (2 s, type `intro`)

**Storyboard** : Intro 2 s : logo B qui se trace, bandeau « GB · Semaine du 03/12 ».

## 3. titre — 2-6 s (4 s, type `titre`)

**Storyboard** : Carton titre : boss, semaine, question du guide. Feu + Ténèbres : notice Netmarble 14-110997 (19/11), GameWith, écran de jeu (captures du 05/12).

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | Dargo : comment monter le Rage Count ? | Dargo: how to push Rage Count? | Rage Count / Rage Count |

Sources : videos/2026-12-03/gb/theorycraft.md §1

## 4. classement — 6-17 s (11 s, type `tableau`)

**Storyboard** : Tableau : joueur, run 1, run 2, total RC (accent) ; dégâts dans chaque run (≈ = non exact) ; lignes « à vérifier » en rouge et sans rang. Relu dans gb.json le 05/12 vers 19 h Paris.

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | RaidenShadow mène, sûr, avec 347 RC sur deux groupes. | RaidenShadow leads, confirmed, with 347 RC over two groups. | 347 RC / 347 RC |
| 5.5 | Willian (407), SNG (386), Ahmad1195, Black Thunder X et Eden restent à vérifier. | Willian (407), SNG (386), Ahmad1195, Black Thunder X and Eden still need checking. | |

Sources : data/runs/2026-12-03/gb.json (relu le 05/12)

## 5. ecart — 17-27 s (10 s, type `points`)

**Storyboard** : 3 cartes : ≈ 97,2 T (Willian, à vérifier) → 37,5 T (mesuré) ; écart 17 RC ; règle « 5,8 % ≈ 1 RC » : ajustement sur 9 points, Dargo seulement, extrapolation hors 172-205 RC.

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | 188 RC contre 205 (à vérifier) : 17 RC d'écart, environ 2,6 fois plus de dégâts. | 188 RC versus 205 (to be checked): a 17 RC gap, about 2.6 times the damage. | ×2,6 / ×2.6 |
| 5.5 | Environ 5,8 % de dégâts de plus font un RC (mesuré sur 172-205 RC). | About 5.8% more damage buys one RC (measured over 172-205 RC). | 1 RC ≈ 5,8 % / 1 RC ≈ 5.8% |

Texte à l'écran :

- Willian 205 RC (à vérifier) : ≈ 97,2 T / *Willian 205 RC (to be checked): ≈ 97.2 T*
- not rimuru play 188 RC : 37,5 T / *not rimuru play 188 RC: 37.5 T*
- +5,8 % de dégâts ≈ +1 RC (ajustement, Dargo seul) / *+5.8% damage ≈ +1 RC (fit, Dargo only)*

Estimations : points[2]

Sources : videos/2026-12-03/gb/theorycraft.md §2 ; data/runs/2026-12-03/gb.json ; data/runs/2026-11-26/gb.json

## 6. build — 27-35 s (8 s, type `build`)

**Storyboard** : 2 colonnes grisées : groupe 1, groupe 2, « 6 chasseurs + SJW : non lus ».

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | Aucun build GB lu. Ahmad1195 : six chasseurs vus sur capture, à vérifier. | No GB build read. Ahmad1195: six hunters seen on a capture, to be checked. | Non lu / Not read |

Sources : videos/2026-12-03/gb/theorycraft.md §4 bis (captures d'Alexis, 05/12) ; data/builds/ (aucun build GB 2026-12-03)

## 7. tc_titre — 35-39 s (4 s, type `titre`)

**Storyboard** : Carton de section.

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | Theorycraft : ce que change le GB. | Theorycraft: what GB changes. | Theorycraft / Theorycraft |

## 8. tc_regles — 39-53 s (14 s, type `tableau`)

**Storyboard** : Tableau 3 lignes : chasseur, perdu, gardé. Perdu en rouge, gardé en vert.

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | En GB, les chasseurs n'utilisent ni QTE ni compétence de soutien. | In GB, hunters use neither QTE nor support skills. | Pas de soutien / No support skill |
| 6.0 | Thalia garde ses buffs d'ultime et de compétence. Lee Bora perd +12 % sur SJW. | Thalia keeps her ultimate and skill buffs. Lee Bora loses +12% on SJW. | −12 % SJW / −12% SJW |

Sources : videos/2026-12-03/gb/theorycraft.md §3 ; guide Netmarble p. 138 (game_rules.json) ; data/db/hunters.json

## 9. tc_team — 53-77 s (24 s, type `team`)

**Storyboard** : Deux colonnes (groupe A, groupe B), cases vertes « vu, à vérifier » apparaissant une à une ; pas de barre de gain.

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | Le groupe Ténèbres de slagate, probablement celui d'Ahmad1195 à 205 RC. | Slagate's Dark group, probably Ahmad1195's at 205 RC. | 2 × 3 / 2 × 3 |
| 9.0 | Agnes Rivera reste avec Thalia : Venerata donne +20 % d'attaque à un Buster Ténèbres. | Agnes Rivera stays with Thalia: Venerata gives +20% attack to a Dark Buster. | +20 % ATQ / +20% ATK |
| 17.0 | Identification visuelle, à vérifier. Gain non chiffré, faute de formule sourcée. | Visual identification, to be checked. Gain not quantified: no sourced formula. | |

Cases de l'équipe :

- **Équipe A** (élément dark)
  - hunter `Agnes Rivera` — observé : Buster Ténèbres : cible de Venerata (+20 % ATQ). Vu chez Ahmad1195 (à vérifier). / *Dark Buster: target of Venerata (+20% ATK). Seen on Ahmad1195 (to be checked).* (source : slagate.com/en/bdg/60 (maj 22/11, revérifié 04/12))
  - hunter `Sian Halat` — observé : Accumulateur Kamish : Dargo résiste à l'accumulation. Vu chez Ahmad1195 (à vérifier). / *Kamish accumulator: Dargo resists accumulation. Seen on Ahmad1195 (to be checked).* (source : slagate.com/en/bdg/60 (maj 22/11, revérifié 04/12))
  - hunter `Thalia De Rossi` — observé : Soutien Chair noble : garde ultime, compétence et noyau en GB. Vu chez Ahmad1195 (à vérifier). / *Noble Flesh support: keeps ultimate, skill and core in GB. Seen on Ahmad1195 (to be checked).* (source : slagate.com/en/bdg/60 (maj 22/11, revérifié 04/12))
- **Équipe B** (élément dark)
  - hunter `Harper` — observé : Briseur en Arrogance glorieuse. Vu chez Ahmad1195 (à vérifier). / *Breaker in Glorious Arrogance. Seen on Ahmad1195 (to be checked).* (source : slagate.com/en/bdg/60 (maj 22/11, revérifié 04/12))
  - hunter `Kang Taeshik` — observé : Accumulateur Poison bleu. Vu chez Ahmad1195 (à vérifier). / *Blue Venom accumulator. Seen on Ahmad1195 (to be checked).* (source : slagate.com/en/bdg/60 (maj 22/11, revérifié 04/12))
  - hunter `Lee Bora` — observé : Soutien : le cercle Ténèbres +10 % dure 210 s (à vérifier). Vu chez Ahmad1195 (à vérifier). / *Support: the Dark circle +10% lasts 210 s (to verify). Seen on Ahmad1195 (to be checked).* (source : slagate.com/en/bdg/60 (maj 22/11, revérifié 04/12))

Rotation : SJW Lune d'ombre + Clé de transfiguration, set Poison bleu 8 ; rotation des IA non relevée. / *SJW Shadow Moon + Transfiguration Key, Blue Venom 8 set; AI rotation not recorded.*

Gain : non calculé (aucune barre estimée)

Estimations : columns[*].slots[*] : identification visuelle sur capture ; chasseurs inconnus dans data/rotations/2026-12-03

Sources : videos/2026-12-03/gb/theorycraft.md §4 ; slagate.com/en/bdg/60 (maj 22/11/2026, revérifié 04/12) ; data/db/hunters.json

## 10. tc_buffs — 77-91 s (14 s, type `barres`)

**Storyboard** : Barres de présence maximale (% du combat) : Applauso, Fioritura, cercle de Lee Bora ; hachurées ESTIMATION.

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | Durée du combat non sourcée, environ 3 min. Chaque buff doit revenir. | Fight length unsourced, about 3 min. Every buff must come back. | ≈ 3 min (à vérifier) / ≈ 3 min (to check) |
| 7.0 | Plafonds théoriques : Applauso 100 %, Fioritura 89 %. | Theoretical caps: Applauso 100%, Fioritura 89%. | 100 % / 89 % / 100% / 89% |

Estimations : durée du combat ≈ 3 min (non sourcée), rows[*] : présence maximale, atteinte seulement si l'IA relance dès que possible

Sources : videos/2026-12-03/gb/theorycraft.md §5 ; data/db/hunters.json

## 11. tc_pistes — 91-105 s (14 s, type `points`)

**Storyboard** : 4 cartes, étiquette THÉORIQUE sur chacune.

| t | FR | EN | Mot-clé (FR / EN) |
| --- | --- | --- | --- |
| 0.3 | Quatre pistes théoriques, à vérifier sur builds et rotations. | Four theoretical leads, to check on builds and rotations. | 4 pistes / 4 leads |

Texte à l'écran :

- Garder Thalia avec Agnes Rivera (Venerata). / *Keep Thalia with Agnes Rivera (Venerata).*
- Juger un soutien GB sur ce qu'il garde, pas sur son rôle de soutien. / *Judge a GB support on what it keeps, not on its support role.*
- Esil Radiru vaut plus en GB : cumul sans plafond (+1,5 à +2 RC, ESTIMATION, à vérifier). / *Esil Radiru is worth more in GB: uncapped stacking (+1.5 to +2 RC, ESTIMATE, to be checked).*
- Mesurer le temps passé en surcharge : Dargo résiste à l'accumulation. / *Measure time spent in Overload: Dargo resists accumulation.*

Estimations : points[0], points[1], points[2], points[3]

Sources : videos/2026-12-03/gb/theorycraft.md §8

## 12. limites — 105-113 s (8 s, type `points`)

**Storyboard** : 5 lignes de limites.

| t | FR | EN |
| --- | --- | --- |
| 0.3 | Pas de build lu, chasseurs des rotations inconnus, cinq scores à vérifier. Non publiable. | No build read, rotation hunters unknown, five scores to check. Not publishable. |

Texte à l'écran :

- Aucun build GB lu / *No GB build read*
- Chasseurs des rotations inconnus / *Rotation hunters unknown*
- Willian, SNG, Ahmad1195, Black Thunder X, Eden : scores à vérifier / *Willian, SNG, Ahmad1195, Black Thunder X, Eden: scores to check*
- 172 RC de Raiden : lu dans un titre / *Raiden's 172 RC: read in a title*
- Durée du combat et départage : non sourcés / *Fight length and tie-break: unsourced*

Sources : videos/2026-12-03/gb/theorycraft.md ; data/rotations/2026-12-03/_rapport.md

## 13. outro — 113-118 s (5 s, type `outro`)

**Storyboard** : Outro 5 s : logo à gauche, 2 emplacements écran de fin à droite, comptes et site, crédits.

Appel à l'action (outro verticale) : Suis le classement chaque semaine / *Follow for weekly rankings*

Durée totale : 118 s.
