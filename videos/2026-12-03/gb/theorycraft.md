# Theorycraft GB — Dargo, la Corne de la mer azur (semaine du 03/12/2026)

Fiche interne, rien de publiable (règle d'Alexis du 03/12). Même démarche que BOT S20-4 (`videos/2026-11-26/bot/theorycraft.md` §8-9). Rédigée le 03/12/2026 sans le PC ; révisée le 04/12 ; **relue le 05/12/2026** (alignée sur `gb.json` de 19 h Paris : seuls RaidenShadow 347 et not rimuru play 188 sont « sûrs » ; Willian est « à vérifier », sans rang) contre `data/runs/2026-12-03/gb.json` et `_lectures.json` (passage PC du 05/12 00:31) : SNG et Eden ajoutés, Ahmad1195 relu sur les captures d'Alexis (run de cette semaine, groupe Ténèbres), conversion RC refaite sur 9 points, Jerim Yung retrouvée dans la base. Toujours aucun build GB lu, aucun BOT classé cette semaine.
Étiquettes : **M** = mesuré (écran Results, `data/runs/`) ; **S** = sourcé (texte du jeu dans `data/db/`, note Netmarble, page slagate datée) ; **E** = estimé ou déduit, à vérifier.

## 1. Règles qui changent tout par rapport au BOT
| Règle | Statut | Conséquence |
|---|---|---|
| Groupe = SJW + équipe A (3) + équipe B (3), 6 chasseurs sans ombre comptée ; 2 groupes, total = meilleur score de chaque groupe | S (guide Netmarble p. 138, `game_rules.json` guild-guild-boss) | Le classement additionne 2 groupes sans chasseur commun. |
| **Les chasseurs n'utilisent ni QTE ni compétence de soutien** | S (idem) | Tout buff porté par une compétence de soutien est **perdu** en GB (§3). Le choix d'un soutien se juge sur ses passifs, son ultime et ses compétences 1-2. |
| Buffs d'équipe passifs : seulement l'équipe du chasseur ; buffs de zone : tous les chasseurs | S (idem) | Un passif « équipe » de A ne touche pas B. Les zones (cercle de Lee Bora) touchent les 6. |
| Effets « par membre Feu/Eau » d'Esil Radiru (A2, A4) et Cha Hae-In : en GB, un cumul **par allié, sans plafond** | S (`hunters.json`, textes d'avancement) | Le seul cas où la règle GB **augmente** un buff (§3). |
| Dargo : forte résistance à l'accumulation élémentaire, il faut accumuler activement pour la surcharge | S (note Netmarble 14-110997, 19/11) | Un accumulateur (Kamish 8) est presque obligatoire : les 3 équipes slagate en ont un (Sian Halat, Christopher Reed, Meri Laine). |
| Éléments recommandés : Feu fixe ; en plus, par semaine : Ténèbres, Eau, Ténèbres, Vent | S (note 14-110997) ; M (écran de jeu) | **Semaine du 03/12 = Feu + Ténèbres** : **Feu et Ténèbres confirmés** (vérifié 05/12) : Feu fixe jusqu'à la saison suivante (notice Netmarble 14-110997 du 19/11 ; GameWith, gamewith.jp/sololeveling/590681) ; Ténèbres = 3e semaine de la séquence Ténèbres, Eau, Ténèbres, Vent (notice) ; l'écran « Recommended Element » d'Ahmad1195 montre une flamme rouge et une lune violette (captures d'Alexis du 05/12, `Capture d'écran 2026-12-05 0730-0735`). Cohérent avec les titres (RaidenShadow « Trevas - Semana 3 », Willian Dark + Fire). Les joueurs jouent un groupe par élément. Seul écart : SNG a un groupe Eau (195 RC, à vérifier). Effet chiffré d'un élément « recommandé » : non publié. |
| Durée d'un combat | non sourcée | Relevés de rotation du 26/11 : 205,5 s de vidéo (entrée et Results compris, `data/rotations/2026-11-26/_rapport.md`). 03/12 : 200 s pour pqw3q_sOO9U (bornes incertaines, `data/rotations/2026-12-03/_rapport.md`). Hypothèse maintenue : ≈ 3 min de combat. |

## 2. Convertir un % de dégâts en RC (M + E, refait le 05/12)
Points du 03/12 (Final Score du groupe, `data/runs/2026-12-03/gb.json`, `_lectures.json`) :
- **lus à l'écran** (7, Results ou sélection du groupe ; exact = chiffre complet, ≈ = non exact) : 175 RC = 18,0 T (RaidenShadow) ; 178 = 21,3 T (Eden, à vérifier : somme des scores ≠ Final Score d'un chiffre) ; 188 = 37,5 T (not rimuru play) ; 191 = 45,0 T (SNG, Feu, à vérifier) ; 205 = ≈ 97,2 T (Willian, Ténèbres ; dégâts non exacts, 1 image) ; 205 = 96,36 T (Ahmad1195, écran de sélection du groupe, captures d'Alexis du 05/12, `Capture d'écran 2026-12-05 0730-0735`) ;
- **titres ou HUD** (2, plus faibles) : 172 = ≈ 15,3 T (RaidenShadow, Ténèbres ; lu sur 6 images, non exact) ; 195 ≈ 52,5 T (SNG, Ténèbres d'après le titre « Fire Dark » ; HUD violet, supposé Ténèbres ; HUD à 0,9 s de la fin ; le Final Score lu, 90,7 G, est très probablement une erreur d'OCR (E : 500 fois sous le HUD)) ; 202 = 83,39 T exact (Willian, Feu, lu sur 2 images : `gb.json` 05/12 ; le titre le donnait déjà).
Ajustement exponentiel : **+5,8 % de dégâts ≈ +1 RC** entre 172 et 205 RC, que l'on prenne les points d'écran seuls ou les 9 (5,76 %) ; écart ≤ 2,1 % sur chaque point, sauf le HUD de SNG (−5 %, normal : ce n'est pas le score final). Formule : **RC ≈ 172 + ln(dégâts / 15,3 T) / 0,056**.
Les 7 points du 26/11 (189 à 203 RC, Eau et Feu) tombent sur la même courbe à ≤ 3,5 % près : la conversion ne dépend ni de la semaine ni de l'élément (M, Dargo seulement). L'ancienne pente (+5,5 %, 26/11 seul) est remplacée.
Règle de lecture (E) : un levier qui donne +x % de dégâts au groupe vaut ≈ ln(1 + x) / 0,056 RC. +5 % ≈ +0,9 RC ; +10 % ≈ +1,7 RC ; +20 % ≈ +3,2 RC.
Limites : un buff qui touche une partie des dégâts (ex. : seulement SJW) vaut moins que son % ; hors de 172-205 RC, extrapolation.

## 2 bis. Ce que dit le classement du 03/12 (aligné le 05/12 sur `gb.json` de ~19 h Paris ; la semaine n'est pas gelée)
Colonnes run 1 / run 2 = RC de chaque groupe ; dégâts « exact » = chiffre complet lu, « ≈ » = non exact. **Seuls RaidenShadow et not rimuru play sont « sûrs » et classés** ; tous les autres sont « à vérifier », sans rang, même s'ils dépassent 347.
| Joueur | Rang | Run 1 | Run 2 | Total RC | Dégâts (run 1 ; run 2) | Statut (`gb.json`) |
|---|---|---|---|---|---|---|
| RaidenShadow | **1** | Feu 175 | Ténèbres 172 | **347** | 18,05 T exact ; ≈ 15,31 T | **sûr** (captures d'Alexis du 04/12 ; run 2 promue sûre par preuves convergentes) |
| not rimuru play | **2** | Ténèbres 188 | (une seule run) | **188** | 37,51 T exact | **sûr** (captures d'Alexis du 04/12) |
| Willian | — | Ténèbres 205 | Feu 202 | 407 | ≈ 97,20 T ; **83,39 T exact** | **à vérifier** : run 1 (205) promue par preuves convergentes mais l'autre run non confirmée ; Final Score Feu hors de la fourchette du HUD ; RC lu sur une seule image ; boss non contrôlé |
| SNG | — | Ténèbres 195 | Feu 191 | 386 | non lu (Final Score Ténèbres mal lu ; HUD ≈ 52,5 T, E) ; ≈ 44,96 T | **à vérifier** |
| Ahmad1195 | — | Ténèbres 205 | (2e groupe non vu) | 205 | ≈ 96,3 T dans `gb.json` ; 96,36 T lu sur les captures d'Alexis du 05/12 | **à vérifier** dans `gb.json` ; run de cette semaine (confirmé par Alexis) ; l'« Eau » du HUD était une erreur de lecture de couleur |
| Black Thunder X | — | Feu 189 | — | 189 | non lu | **à vérifier** |
| Eden(이든) | — | Feu 178 | — | 178 | ≈ 21,28 T | **à vérifier** (contrôle de somme en échec) |
Éléments de la semaine : Ténèbres + Feu (Netmarble 14-110997 du 19/11 : Feu fixe, Ténèbres = 3e semaine de la séquence ; mêmes éléments que les titres). Pas de groupe Eau ici.
Ce que ça change (E sauf mention) :
1. **Ténèbres > Feu chez Willian** : ≈ 97,20 T contre 83,39 T (exact), soit ≈ +16,6 % de dégâts (≈ +3 RC). Cohérent avec slagate (Ténèbres « 205+ », Feu « 200+ »). Chez RaidenShadow c'est l'inverse (Feu 175 > Ténèbres 172) : l'élément fort dépend du compte. Conseil par défaut : le meilleur groupe sur l'élément où le compte a son Buster et ses armes de SJW les plus montés.
2. **L'écart vient du compte, pas de la composition** : 205 contre 188 RC = ≈ ×2,6 de dégâts ; 205 contre 175 = ×5,4. Les leviers du §8 valent chacun +1 à +3 RC (estimation) : ils départagent le haut du classement, ils ne comblent pas 17 RC.
3. **Totaux de deux groupes** : RaidenShadow 347 est le seul total « 2 groupes » sûr. Willian (407) et SNG (386) sont plus hauts mais **à vérifier** : tant qu'ils ne sont pas confirmés, ils n'ont pas de rang et ne détrônent pas RaidenShadow.
4. Priorité de lecture des builds : Willian (205 + 202, vidéo wJ6zC6RxXow), puis SNG (rKg3N0mbB1s), puis Ahmad1195 (composition déjà visible, §4 bis), puis RaidenShadow et not rimuru play (sûrs, mais plus bas ou un seul groupe).

## 3. Ce que chaque soutien garde ou perd en GB (S, valeurs A0 sauf mention)
| Chasseur (équipe slagate) | Perdu (porté par le soutien) | Gardé |
|---|---|---|
| **Thalia De Rossi** (Ténèbres A) | [Polline] noyau et compétences de base Ténèbres +15 %, 30 s ; surcharge Ténèbres de SJW +15 % | [Fioritura] (ultime, recharge 45 s) Ténèbres +20 % (A3 **+25 %**, 40 s) ; [Applauso] (compétence 2, recharge 12 s) SJW + Ténèbres taux crit +10 % / dégâts crit +20 % (A5 +25 / +40 %, 40 s) ; [Fatale] (attaque de noyau) dégâts subis +10 % (A5 **+20 %**, 40 s) ; [Venerata] ATQ **+20 %** permanent sur le Buster Ténèbres : **Agnes Rivera** est Buster élémentaire Ténèbres dans la même équipe (en BOT, sans Buster, l'effet était perdu) ; A2 Ténèbres +3 % par allié Ténèbres. |
| **Lee Bora** (Ténèbres B) | SJW ATQ / taux crit / dégâts crit **+12 %** (soutien, équipe 100 % Ténèbres) ; [Charme] du soutien | [Charme] subis **+15 %**, 30 s, aussi par son **passif** (attaque de noyau ou Tempête) ; cercle de la compétence 1 : Ténèbres +10 % aux chasseurs dedans, **210 s** (une pose couvre le combat si les IA restent dedans : E) ; A3 ATQ Ténèbres +5 % ×2, 30 s ; A4 dégâts subis de l'équipe −30 %. |
| **Esil Radiru** (Feu A) | SJW compétence d'arme Feu +20 %, 25 s ; [Point faible] Feu subis +10 % et subis +10 % | A2 ATQ +3 % **par allié Feu, sans plafond en GB** (S : texte A2 du wiki, « In Guild Boss mode, the effect now stacks once per ally […] and the stack limit is removed », `hunters.json`) ; A4 pénétration +4 % par allié Feu, sans plafond. Avec 3 alliés Feu dans son équipe : +9 % / +12 % ; si les 6 du groupe comptent : **+18 % / +24 %** (E : « par allié » contre « passif = équipe seulement » du guide ; à trancher sur une vidéo). |
| **Yuqi** (Feu B) | [Breakdance] (soutien) : compétences de base +10 %, Feu +10 %, dégâts sur Bris +30 %, 20 s | A5 [Breakdown] subis +20 %, Feu subis +25 %, 30 s ; [Afterglow] A5 compétences de base et ultime +30 %, dégâts crit +20 %, 30 s ; [FOREVER] dégâts +5 % ×3. |
| **Yoo Soohyun** (Feu B) | Bonus du soutien lié à la pénétration de SJW (18 %) | A2 Feu +12 % par allié Feu (×3 = +36 %, sur elle seule) ; A4 ATQ +10 % par allié Feu. |
| **Jerim Yung** (Feu A, soutien en Chair noble ; = *Jung Yerim* du wiki EN, `hunters.json` id `jung-yerim`, rapprochement de nom à confirmer) | [Guardian Fortress] (soutien) : pénétration ATQ et DEF de SJW +12 % (équipe 100 % Feu) ; [Radiant Blessing] surcharge Feu +30 %, 30 s | Presque tout passe par l'ultime et les compétences : [Holy Bond] (ultime, Feu) ATQ +15 %, dégâts crit +20 %, 20 s (A5 **+25 % / +40 %, 40 s**) ; A1 [Mark of the Oath] (compétence 1, recharge 8 s) Feu +20 %, 20 s ; A1 [Prayer of the Holy Flame] (ultime) Feu +20 %, 20 s (A3 **+25 %, 40 s**) ; A1 [Unwavering Oath] (ultime) dégâts d'ultime +20 % au Buster Feu (Liu Zhigang dans son équipe : rôle Buster à vérifier) ; A4 ATQ +3 % par allié Feu (cumul GB non précisé). Texte du wiki, non vérifié en jeu. |

Lecture (E) : **Jerim Yung est le soutien Feu qui perd le moins** en GB (seul le bonus de pénétration de SJW et la surcharge passent par le soutien) ; c'est cohérent avec son choix par slagate. En Ténèbres, **Thalia garde plus que Lee Bora** (Fioritura, Applauso, Fatale et Venerata passent par l'ultime, les compétences et le noyau), alors que le principal apport de Lee Bora à SJW (+12 % ×3 lignes) passe par le soutien. C'est l'inverse du constat BOT à A0 (§9 de la fiche BOT). Slagate les joue toutes les deux (A : Thalia, B : Lee Bora), ce qui est cohérent : le soutien Ténèbres de B n'a pas d'équivalent meilleur en base.

## 4. Les équipes de référence (S : slagate.com/en/bdg/60 et /61, maj 22/11/2026, lues le 03/12)
| Groupe | Équipe A | Équipe B | SJW |
|---|---|---|---|
| **Ténèbres, RC 205+** | Agnes Rivera (Flamme de Surtur), Sian Halat (Obsession de Kamish), Thalia De Rossi (Chair noble) | Harper (Arrogance glorieuse), Kang Taeshik (Poison bleu), Lee Bora (Chair noble) | Lune d'ombre + Clé de transfiguration ; Poison bleu 8 ; QTE Attaque surprise, Rafale, Foulée de l'ombre ; bénédictions Nous ne faisons qu'un, Réveil, Marche ou crève, Posture de fer |
| **Feu, RC 200+** | Liu Zhigang (Surtur), Jerim Yung (Chair noble), Esil Radiru (Arrogance) | Yoo Soohyun (Poison bleu), Christopher Reed (Kamish), Yuqi (Arrogance) ; alternative Gina | Rugissement + Courroux de Kamish ; Poison bleu 8 ; bénédictions Perception aiguisée, Réveil, Marche ou crève / Nous ne faisons qu'un, Toucher de l'exécuteur |
| Eau (semaine du 26/11), RC 200+ | Kang Taeshik, Meri Laine, Thalia | Elena Renault, Seorin, Go Gunhee (Gardien sacré) | page /bdg/62, maj 01/12 |

Chaque équipe suit la même grille que le BOT : 1 Buster ou Striker + 1 accumulateur en Kamish + 1 soutien en Chair noble, ou un Briseur en Arrogance glorieuse. Attention : la page Eau met Kang Taeshik et Thalia (Ténèbres) dans une équipe Eau ; à vérifier sur la page (erreur de saisie possible).

## 4 bis. Le groupe Ténèbres d'Ahmad1195 (M, captures d'Alexis du 05/12, `Capture d'écran 2026-12-05 0730-0735`)
Écran « Form Team / Guild Boss Mode », score 96 364 870 583 862, puissance totale de l'équipe 19 765 265. Six chasseurs niveau 170, tous Ténèbres, A5 visibles sur les cartes. Identification **visuelle, à vérifier** par Base de données (portraits) :
| Équipe A | Équipe B |
|---|---|
| Thalia De Rossi (probable) | Lee Bora (probable) |
| Sian Halat (probable) | Kang Taeshik (SR, probable) |
| Agnes Rivera (probable) | Harper (probable) |
Successeur niveau 170 présent. SJW : 2 armes niveau 130 (identification à faire). Si l'identification se confirme, c'est **exactement le groupe Ténèbres de slagate** (§4) : la composition slagate tient au sommet du classement (205 RC).

## 5. Buffs face à la durée du combat (≈ 3 min, E)
Contrairement au BOT (19,5 s : une pose suffit), en GB chaque buff doit **revenir**. Plafond de présence = durée / recharge (S), atteint seulement si l'IA relance dès que possible (E).
| Buff | Durée | Recharge de la source | Présence max |
|---|---|---|---|
| Thalia [Applauso] A5 (compétence 2) | 40 s | 12 s | 100 % |
| Thalia [Fioritura] A3 (ultime) | 40 s | 45 s + jauge | ≤ 89 % |
| Thalia [Fatale] A5 (attaque de noyau) | 40 s | jauge de noyau | ≈ 100 % (E) |
| Lee Bora [Charme] (passif, noyau) | 30 s | jauge de noyau | ≈ 100 % (E) |
| Lee Bora cercle (compétence 1) | 210 s | 8 s | 100 % si l'IA reste dedans |
| Yuqi [Breakdown] A5 | 30 s | non sourcée | ? |
| Sian [Serment de victoire] A2 (surcharge Ténèbres +20 %) | infinie | — | 100 %, mais seulement sur cible en surcharge : Dargo résiste à l'accumulation, donc la part de temps en surcharge décide (non mesurée) |
| Chair noble [Gloire] (dégâts +20 %, relais ou soutien) | 20 s | — | **à vérifier** : sans soutien et sans relais manuel, ce bonus 8 pièces se déclenche-t-il en GB ? |
| Arrogance glorieuse (crit +15 %, soutien ou ultime d'un briseur) | 60 s | ultime 45 s | 100 % via l'ultime (soutien perdu) |
Conséquence (E) : en GB, les set 8 pièces déclenchés par le **soutien** (Chair noble, Arrogance) perdent une de leurs deux portes d'entrée. Seuls l'ultime ou un relais les déclenchent. Question n° 1 à vérifier en vidéo : à quelle fréquence l'IA lance ses ultimes.

## 6. Leviers inventoriés (base complète, statut GB)
- **Variable** : 2 × 3 chasseurs (élément de la semaine), sets 8 pièces selon la classe (Poison bleu SJW, Kamish accumulateur, Chair noble soutien, Arrogance briseur, Surtur Buster), armes de SJW (Feu : Courroux et Rugissement de Kamish, sortis le 19/11 ; Ténèbres : Lune d'ombre + Clé), compétences et runes de SJW, 3 QTE de SJW, bénédictions (8), noyaux, gemmes (nouveaux emplacements 19/11), passifs de boss (Légia, Monarque des ombres, Velvet).
- **Fixe** : A5/A10 compte max, stats cibles slagate (taux crit 10 000-20 000, dégâts crit 200-220 %, pénétration 25-40 %, hausse des dégâts 30 %).
- **Exclu en GB** : QTE et soutiens des chasseurs (règle), ombres (non comptées dans le groupe, à vérifier : slagate n'en liste pas), successeur : **présent** dans l'écran de groupe d'Ahmad1195 (case « Successors », niveau 170, M, capture d'Alexis), donc autorisé en GB ; rémanent : non vu, Esprit combatif (actif à 40 s d'après les règles du **BOT** ; en GB, règle non sourcée : si elle s'applique, il couvre ≈ 3/4 du combat, à vérifier).

## 7. Simulateur
**Pas testable aujourd'hui** : (1) en GB seul SJW est piloté, les 6 chasseurs sont des IA dont on ne connaît pas l'ordre des actions ; (2) aucune run GB n'a de build lu (`data/builds/2026-11-12/gb/` : 9 × `pas_de_build` ; rien pour le 03/12) ; rotations du 03/12 relevées (wJ6zC6RxXow : 35 événements ; pqw3q_sOO9U : 41 ; rKg3N0mbB1s : 43 ; qXP0zbsJjxw : 0, 9 s seulement), toutes « chasseurs inconnus » et à vérifier (`data/rotations/2026-12-03/_rapport.md`) ; (3) durée du combat non sourcée ; (4) le moteur actuel minimise un chrono, le GB maximise des dégâts en temps fixe. Extension spécifiée pour Code : `videos/_optim/SPEC_OPTIM.md` §8. La conversion §2 (5,8 % ≈ 1 RC, 9 points du 03/12 + 7 du 26/11) servira de sortie (Δ RC au lieu de Δ s).

## 8. Pistes chiffrées (toutes E, à vérifier)
1. Groupe Ténèbres : garder Thalia en équipe A **avec Agnes Rivera** : Venerata (+20 % ATQ permanent sur Agnes, S) n'existe qu'avec un Buster Ténèbres. Sur les seuls dégâts d'Agnes (part inconnue), +20 % ATQ < +20 % dégâts.
2. Ne pas juger un soutien GB sur son soutien : Lee Bora perd +12 % ATQ/crit sur SJW. Si SJW fait l'essentiel des dégâts du groupe (« SJW DPS » chez slagate), c'est ≈ −1 à −2 RC face à un soutien dont le bonus passe par l'ultime (estimation grossière via §2, part de SJW non mesurée).
3. Groupe Feu : Esil Radiru vaut plus en GB qu'ailleurs (cumul sans plafond). Si les 6 alliés comptent : +9 % ATQ et +12 % pénétration de plus que le plafond normal pour son équipe (≈ +1,5 à +2 RC, E). Le groupe Feu étant 3 RC sous le Ténèbres chez Willian, c'est le groupe où un levier compte le plus pour le total.
4. Accumulateur : Dargo résiste à l'accumulation ; mesurer le temps passé en surcharge sur la meilleure vidéo GB (PC) : c'est le multiplicateur que Sian A2 (+20 %) et Christopher Reed (Touchdown +15 %, 90 s) attendent. Vidéo à utiliser : wJ6zC6RxXow (Willian, Ténèbres 205 ; statut à vérifier, sert à l'analyse, pas au classement).
5. Willian et Ahmad1195 sont à 205 RC en Ténèbres (tous deux à vérifier) : ≈ 97,20 T contre 96,36 T (≈ 0,9 %, ≈ 0,15 RC, sous l'incertitude des lectures). Règle de départage GB en cas d'égalité : non sourcée (à vérifier, Classements).
6. Chez SNG, le groupe Ténèbres (195, à vérifier) dépasse le groupe Feu (191), comme chez Willian. (L'ancienne lecture « groupe Eau hors recommandation » était une erreur de lecture de couleur, 05/12.)

Sources : guide Netmarble p. 138 (`game_rules.json`, vu 16/11) ; notes 14-110997 (19/11/2026) ; slagate.com/en/bdg/60, 61, 62 (lus 03/12/2026) ; `data/db/hunters.json` ; `data/runs/2026-11-26/gb.json` ; `data/runs/2026-12-03/gb.json`, `_lectures.json`, `data/rotations/2026-12-03/_rapport.md` et titres YouTube (relus 05/12) ; slagate.com/en/bdg/60 (maj toujours 22/11, revérifié 04/12).
