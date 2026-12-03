# Theorycraft BOT — Baruka S20-4 (semaine du 12/11/2026)

Dossier de justification de la partie theorycraft de `video.json` (scènes `tc_*`). Compte au maximum. Rédigé le 03/12/2026.
Règle : **observé** = lu dans une run (fichier cité) ; **déduit** = raisonnement sur données sourcées, marqué « à vérifier » ; **théorique** = choix non vu en run.

## 1. Ce que font les 4 runs dont le build est lu
Runs : 크리스 (znpyCNWml3I, 19.5xx), aaaaaaaaaaaa (a-923ClD9Rc, 19.558), Rui (Lt84IhMjBvM, 19.754), LATOYA (Bi5TrN5d1_E, 28.349 confirmé). 홀맨 : pas de build lu.
Source : `data/builds/2026-11-12/bot/bot-2026-11-12-<id>-1.json` (statut `build_partiel`, `a_verifier`).

| Élément | Lu | Runs |
|---|---|---|
| SJW : set Poison bleu du Concepteur (6 à 7 pièces lues sur 8) | 4/4 | toutes |
| Un chasseur en Arrogance glorieuse | 4/4 | toutes |
| Un chasseur en Obsession de Kamish | 4/4 | toutes |
| Un chasseur en Chair noble | 4/4 | toutes |
| Ombre Beste en 1re position | 4/4 | toutes |
| Ombre Brute | 3/3 lues | 크리스, aaaa, Rui |
| Pouvoir rémanent Rockpasa | 3/3 lues | 크리스, aaaa, Rui |
| QTE Foulée de l'ombre | 3/3 lues | aaaa, Rui, LATOYA |
| Bénédiction Posture de fer | 3/3 lues | aaaa, Rui, LATOYA |

Conclusion : **une seule composition** dans le haut du classement. L'écart (19,5 → 19,75 s) vient de l'exécution, pas de l'équipe.

## 2. Qui sont les 3 chasseurs (déduit, à vérifier)
Le pipeline n'a identifié qu'un chasseur : **Sian Halat** (aaaa, position 2, set Kamish). Les deux autres se déduisent par le set, chaque set ayant un « porteur type » (classe qui active le bonus 8 pièces, `data/db/artifact_sets.json`) :
- **Arrogance glorieuse** → bonus pour SJW ou un **Briseur**. Briseur Ténèbres recommandé dans ce set par slagate : **Son Kihoon** (slagate.com/en/builds/son-kihoon, set Glorious Arrogance, vu le 03/12).
- **Obsession de Kamish** → bonus pour un **Accumulateur élémentaire** : **Sian Halat** (identifié ; slagate : set BEST Kamish, maj 19/11).
- **Chair noble** → bonus pour un **Soutien**. Soutiens Ténèbres sortis avant le 12/11 et recommandés en Chair noble par slagate : **Isla Wright** ou **Lee Bora** (pages slagate, vues le 03/12). Non tranché : « à vérifier ».
- Élément : les 3 sont Ténèbres → équipe **Ténèbres**, cohérente avec la team Ténèbres de la tier list slagate (Son Kihoon + Sian Halat + …).
- Limite : l'arme « Farceuse » lue sur 2 chasseurs est l'arme exclusive de Charlotte (`data/db/hunters.json`) : lecture probablement fausse, signalée à Builds.

## 3. Équipe théorique (compte au maximum)
| Case | Choix | État | Pourquoi |
|---|---|---|---|
| SJW | Poison bleu 8 pièces | observé 4/4 | 8 pièces sur SJW : dégâts infligés +120 %, pénétration de défense +20 % (texte du set). |
| Briseur | Son Kihoon, Arrogance glorieuse | observé (set 4/4), identité déduite | Soutien « Drapeau de domination » : zone 30 s, dégâts Ténèbres subis +30 %. Set : dégâts critiques équipe +35 % (40 s) et taux critique +15 % (60 s). |
| Accumulateur | Sian Halat, Obsession de Kamish | observé (aaaa) | Kamish 8 sur accumulateur : dégâts de surcharge +50 %, équipe +30 %, dégâts de faiblesse élémentaire +20 %. |
| Soutien | **Thalia De Rossi**, Chair noble | **THÉORIQUE** | Sortie le 19/11 (après S20-4, donc absente des runs). Équipe 100 % Ténèbres → surcharge Ténèbres de SJW +15 % ; [Polline] 30 s : attaque principale et compétences de base Ténèbres +15 %. Soutien de surcharge : va avec Kamish (sources : `data/db/hunters.json`, forum Netmarble 14/110997 ; slagate bdg/62 la joue en Chair noble). |
| Ombre 1 | Beste | observé 4/4 | — |
| Rémanent | Rockpasa | observé 3/3 | 7000 % d'attaque, dégâts de Bris tout-puissants (`data/db/remnant_powers.json`). |

**Gain de temps : non calculé.** Il faudrait la formule de dégâts et les stats des comptes ; aucune source ne les donne. Pas de barre de gain (règle du gabarit §4.2).

## 4. Fenêtres de buffs face à la durée du combat
Durée d'une run du top : ≈ 19,5 s. Durées tirées des textes de la base :
| Buff | Durée | Source |
|---|---|---|
| Arrogance glorieuse (critique +15 %, après soutien/ultime du briseur) | 60 s | set |
| Chair noble [Iron Body] (faiblesse élémentaire +25 %) | 45 s | set |
| Arrogance glorieuse (dégâts critiques +35 %, après un coup de Bris) | 40 s | set |
| Zone de Son Kihoon (Ténèbres subis +30 %) | 30 s | chasseur |
| Thalia [Polline] | 30 s | chasseur |
| Chair noble [Glory] (dégâts +20 %) | 20 s | set |
| Kamish [Burning Obsession] (+40 % compétences, délai 20 s) | 20 s | set |

Lecture : **tous les buffs durent plus longtemps que le combat**. Une seule activation suffit, à condition qu'elle arrive tôt : chaque seconde de retard au début est une seconde de combat sans le buff. Kamish (délai 20 s, durée 20 s) ne se déclenche qu'**une fois** par run : déclenché dans les 0,5 premières secondes, il couvre tout le combat ; déclenché à 5 s, il couvre encore toute la fin. Déduction, à vérifier en run (instant de la 1re surcharge non relevé).

## 5. Phase 2 = là où se joue l'écart
홀맨 : phases 9,373 / 5,142 / 5,002 s ; Rui : 9,341 / 5,451 / 4,962 s (`data/rotations/2026-11-12/_rapport.md`). Phase 1 quasi égale, phase 3 même plus rapide chez Rui : les 0,309 s se perdent en phase 2, celle des changements de chasseur (12,8 et 15,4 s).

## 6. Pistes (théoriques, à vérifier)
1. Remplacer le soutien par Thalia De Rossi dès la prochaine saison Ténèbres.
2. Déclencher les soutiens (zone de Son Kihoon, Chair noble) dans la phase 1 : leur durée couvre tout le combat.
3. Provoquer la 1re surcharge tôt : le buff de Kamish (20 s) couvre alors tout le combat.
4. Travailler la phase 2 : c'est là que Rui perd 0,309 s sur 홀맨.

## 7. Premiers résultats du simulateur (SPEC_OPTIM v2, 03/12/2026) : tout « à vérifier »
Source : `videos/2026-11-26/bot/optim/_rapport.md` (500 tirages, graine 20261203).
- **Le modèle n'est pas encore fidèle.** Calé exactement sur 홀맨 (3 phases), il se trompe d'1 s sur X SLA et ne peut pas rejouer Rui (pas de temps de jeu relevé). Rejouée « au plus tôt », la run de 홀맨 tomberait à 12,7 s, et les meilleures rotations trouvées à 6-8 s : impossible face à un top à 19,5 s. Le relevé ne compte que 10 actions en 19,5 s ; le reste (animations, déplacements, PM, transitions de phase) n'est pas mesuré, donc le modèle « comprime » le temps. **Aucun Δ contre la run réelle n'est utilisable.**
- **Ce qui tient en relatif (même modèle, une option change)** :
  - les sets observés (Arrogance sur le briseur, Chair noble sur le soutien, Kamish sur l'accumulateur) battent les permutations testées de +2 à +4 s : le modèle retrouve le choix du top, bon signe de cohérence ;
  - le rémanent (Rockpasa) compte : +2,5 s sans lui (médiane) ;
  - ombre chef : Blades −0,14 s, toutes les autres dans ±0,3 s de Beste, qui reste le choix observé (écart dans le bruit) ;
  - gemmes de Vitesse 10 % : −0,87 s, **mais** l'effet de la Vitesse (vitesse d'animation ?) n'est sourcé nulle part : hypothèse pure.
- **Équipe théorique** : l'équipe avec Thalia testée par le simulateur (Lim Tae-gyu + Sian Halat + Thalia) ne fait pas mieux que la base (+0,09 s médian). La combinaison retenue ici (Son Kihoon + Sian Halat + Thalia), évaluée le 03/12 contre la base (Isla Wright) optimisée pareil : Δ médian −0,33 s, 5-95 % −3,25 / +0,18 s, meilleure dans moins de 95 % des tirages → **pas d'écart démontré**. Le choix de Thalia reste théorique.
- **Pour rendre le simulateur fiable** : le relevé complet des actions et de leur animation (SPEC_OPTIM §2) sur les 3 meilleures runs, sur le PC, dès que les téléchargements reprennent. D'ici là, rien du simulateur n'entre dans une vidéo.

## 8. Rotation à la seconde (mesuré / sourcé / estimé)
Légende : **M** = mesuré sur 홀맨 (`data/rotations/2026-11-12/bot/YSJFLd_OXww.json`, 3 instants sur 10 interpolés depuis le temps vidéo) ; **S** = chiffre du texte du jeu (`data/db/`, sources fandom/slagate/forum) ; **E** = estimé ou proposé, à vérifier. Phases : fin à 9,373 / 14,515 / 19,517 s (M).

| Instant | Action | Statut | Chiffre et raison |
|---|---|---|---|
| 0 s | **Rockpasa** (proposé) | E | Pré-délai 5 s (S) → impact ≈ 5 s, dans la phase 1 (9,37 s). Phases 2 et 3 durent 5,14 et 5,00 s (M) : lancé à l'apparition du boss, l'impact tomberait à la toute fin de la phase. Seule la phase 1 laisse ≈ 4 s de combat après le Bris. Hypothèse : on ne peut pas lancer avant l'apparition du boss suivant. Instant réel du rémanent chez 홀맨 : non relevé. |
| 0,5 s | SJW compétence 1 | M | Recharge 15 s → de nouveau prête à 15,5 s (phase 3). |
| ≤ 2 s | **Son Kihoon : soutien** (proposé) | E | Zone 30 s : Ténèbres subis **+30 %**, ATQ du boss −25 % (S). Lancé à 2 s, elle couvre jusqu'à 32 s, donc tout le combat. Même geste = Arrogance glorieuse : taux critique équipe **+15 %**, 60 s (S, soutien ou ultime d'un briseur). Non vu dans les 10 actions relevées. |
| 2,9 s | Son Kihoon compétence 1 | M (porteur déduit) | Zone 30 s : Ténèbres subis +5 % (+10 % à A3) (S). Couvre jusqu'à 32,9 s. |
| 4,4 s | Relais vers le soutien | M | Chair noble 8 : relais ou soutien → [Gloire] dégâts équipe **+20 %**, 20 s → jusqu'à 24,4 s, au-delà de la fin (S). Gagner 1 s ici = 1 s de plus sous +20 % ; au plus tôt possible. |
| 9,9 s | Compétence 2 (porteur à vérifier) | M | Recharge 14 s. |
| 12,9 s | Relais | M | — |
| ≈ 13,7 s | SJW ultime | E (instant estimé) | Poison bleu 8 : ATQ et DÉF **+2,5 %/s**, 30 cumuls max (S). À 13,7 s : 13 cumuls = +32,5 % ; à 2 s : +5 % ; à 19 s : +47,5 %. Hypothèse : cumuls depuis le début du combat, conservés aux relais (« permanent »). L'ultime gagne à venir tard, tant qu'il ne retarde pas la fin de phase. |
| 15,5 s | Relais | M | — |
| 15,9 s | Ultime du chasseur | M | Recharge 45 s (S) : une seule fois par run. |
| 18,4 s | Relais, puis SJW compétence 2 | M | — |

**Ce que disent les chiffres** (S, déduction E) :
- Recharges face à 19,5 s : ultimes 45 s, soutiens 25 s, QTE 20 s, Sian compétence 2 22 s → **une fois chacun** ; Son Kihoon compétences 15 s → deux fois au plus (0 et 15 s). L'ordre compte plus que la répétition.
- Esprit combatif s'active à 40 s (game_rules) : jamais atteint dans une run de 19,5 s.
- Son Kihoon (passif, S) : quand l'équipe met le boss en Bris, durée du Bris +3 s, jauges de noyau et de puissance de Kihoon remplies à 100 %, [Posture de combat] Ténèbres +20 %. Le Bris de Rockpasa à ≈ 5 s rend donc l'ultime de Kihoon disponible dès la phase 1 (E ; chez 홀맨 un ultime de chasseur part à 15,9 s).
- Kamish 8 : 1re surcharge → +40 % compétences de noyau, de base et ultime, 20 s, recharge 20 s (S). Déclenchée à t, couvre jusqu'à t + 20 s ≥ 19,5 s : chaque seconde de retard au départ est perdue (instant de la 1re surcharge non relevé).

## 9. Chaque ajout ou retrait, chiffré
Le simulateur n'est **pas fidèle** (base rejouée en 12,7 s au lieu de 19,5 s, `optim/_rapport.md`) : ses Δ ne valent qu'entre variantes. Aucune formule de dégâts n'est sourcée : les % ci-dessous ne se convertissent pas en secondes.

| Changement | Ce que dit le texte du jeu (S) | Δ simulateur | Verdict |
|---|---|---|---|
| Isla Wright → **Thalia** | Soutien : surcharge Ténèbres de SJW +15 %, [Polline] noyau et compétences de base Ténèbres +15 %, 30 s. A1 : [Fatale] dégâts subis +10 % (A5 **+20 %**, 40 s), [Applauso] SJW + Ténèbres critique +10 % / dégâts critiques +20 % (A5 **+25 % / +40 %**, 40 s), [Fioritura] Ténèbres +20 % (A3 +25 %, 40 s). Coût : Fatale demande son attaque de noyau, Applauso sa compétence 2, Fioritura son ultime → 3 actions de Thalia à caser dans 19,5 s. [Venerata] (ATQ +20 %) vise un « Buster » Ténèbres : Sian est accumulateur, effet peut-être perdu (E). | −0,33 s médian (−3,25 / +0,18) | Non démontré |
| Isla Wright → **Lee Bora** | Soutien : [Charme] dégâts subis **+15 %**, 30 s ; équipe 100 % Ténèbres → ATQ, taux et dégâts critiques de SJW **+12 %**. Compétence 1 : cercle Ténèbres +10 % (210 s) aux alliés dedans. A3 : ATQ Ténèbres +5 % ×2, 30 s. | −0,89 s médian (−4,49 / +2,81), A0, non robuste (Code, 03/12) | Non démontré ; Thalia sur le même tirage : +0,24 s médian, écart Thalia / Isla sous le bruit. À A0, Lee Bora donne plus que Thalia sur SJW (+12 % ATQ/crit contre surcharge +15 %) ; à A5, Thalia dépasse Lee Bora sur chaque ligne comparable (subis +20 % contre +15 %, crit +25/+40 contre +12/+12) (E) |
| Ce qu'Isla apporte et qu'on perd | A2 : **Vitesse équipe +10 %**, ATQ Ténèbres +12 % de sa DÉF de base ; A4 : Ténèbres +3 % par chasseur Ténèbres (×3 = +9 %) ; compétence 2 [Tour] Ténèbres +10 %, 16 s (A1) ; [Mort] ultimes Ténèbres +12 %, 16 s. | — | Si la Vitesse accélère les animations (hypothèse du levier « gemmes »), perdre Isla coûte ses +10 %. |
| Beste → Lames | Pén. déf. +8 % → ATQ +7 % (général). | −0,14 s (≥ 95 % des tirages) | Indicatif seulement : l'ATQ +7 % s'ajoute à Poison bleu (+32,5 % à 13 s), l'écart se dilue. Garder Beste (4/4 observé) tant que le modèle n'est pas fidèle. |
| Beste → Uros / Kaisel / Igris | Ténèbres +9 % / ultime +9 % / taux critique +8 %. | −0,00 / +0,00 / −0,01 s | Dans le bruit. |
| Beste → Tusk | Attaque de noyau +40 %. | +0,26 s médian | Moins bien : peu d'attaques de noyau dans la rotation relevée. |
| Beste → Brute | Eau +9 %. | — | **À écarter** : équipe 100 % Ténèbres, bonus nul. |
| Rockpasa → Baran / Légia / Yogmund | Texte identique : 7000 % ATQ, pré-délai 5 s, 1 utilisation, Bris tout-puissant ; le +500 % ne vaut que dans un étage précis de l'Atelier de la lumière brillante, pas en BOT. Seule différence : renversement (Baran) ou en l'air (autres). | — | **Identiques sur le papier** ; seule la durée d'animation (non mesurée) peut les départager. |
| Sans rémanent | Un Bris tout-puissant en moins ; le boss en Bris subit « nettement plus » de dégâts (note Netmarble, sans chiffre). | +2,46 s médian | À garder. |
| Sets permutés | Chaque bonus 8 pièces exige sa classe : Poison bleu sur SJW (+120 % dégâts), Arrogance sur briseur (dégâts crit +40 %, taux crit équipe +15 %), Kamish sur accumulateur (surcharge +50 %, faiblesse élémentaire équipe +20 %), Chair noble sur soutien. Hors de sa classe, la clause saute. | +2 à +4 s | Garder l'attribution observée. |
| Gemmes Vitesse 10 % | Effet de la Vitesse non sourcé. | −0,87 s (≥ 95 %) | Hypothèse pure, pas dans la vidéo. |

Limites : valeurs au rang « général » et à A5 supposés (compte max) ; la base marque `null` pour Beste au rang général alors que le texte donne 8 % (signalé à Base de données).
