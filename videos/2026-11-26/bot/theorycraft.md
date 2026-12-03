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
- **Équipe théorique** : l'équipe avec Thalia testée par le simulateur (Lim Tae-gyu + Sian Halat + Thalia) ne fait pas mieux que la base (+0,09 s médian). La combinaison retenue ici (Son Kihoon + Sian Halat + Thalia) n'a pas été évaluée : demandé à Code. Le choix de Thalia reste théorique et non chiffré.
- **Pour rendre le simulateur fiable** : le relevé complet des actions et de leur animation (SPEC_OPTIM §2) sur les 3 meilleures runs, sur le PC, dès que les téléchargements reprennent. D'ici là, rien du simulateur n'entre dans une vidéo.
