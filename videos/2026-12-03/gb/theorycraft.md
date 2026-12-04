# Theorycraft GB — Dargo, la Corne de la mer azur (semaine du 03/12/2026)

Fiche interne, rien de publiable (règle d'Alexis du 03/12). Même démarche que BOT S20-4 (`videos/2026-11-26/bot/theorycraft.md` §8-9). Rédigée le 03/12/2026 sans le PC ; **révisée le 04/12/2026** avec le classement à jour (§2 bis) et les 6 points RC/dégâts de la semaine (§2). Toujours aucun build GB lu.
Étiquettes : **M** = mesuré (écran Results, `data/runs/`) ; **S** = sourcé (texte du jeu dans `data/db/`, note Netmarble, page slagate datée) ; **E** = estimé ou déduit, à vérifier.

## 1. Règles qui changent tout par rapport au BOT
| Règle | Statut | Conséquence |
|---|---|---|
| Groupe = SJW + équipe A (3) + équipe B (3), 6 chasseurs sans ombre comptée ; 2 groupes, total = meilleur score de chaque groupe | S (guide Netmarble p. 138, `game_rules.json` guild-guild-boss) | Le classement additionne 2 groupes sans chasseur commun. |
| **Les chasseurs n'utilisent ni QTE ni compétence de soutien** | S (idem) | Tout buff porté par une compétence de soutien est **perdu** en GB (§3). Le choix d'un soutien se juge sur ses passifs, son ultime et ses compétences 1-2. |
| Buffs d'équipe passifs : seulement l'équipe du chasseur ; buffs de zone : tous les chasseurs | S (idem) | Un passif « équipe » de A ne touche pas B. Les zones (cercle de Lee Bora) touchent les 6. |
| Effets « par membre Feu/Eau » d'Esil Radiru (A2, A4) et Cha Hae-In : en GB, un cumul **par allié, sans plafond** | S (`hunters.json`, textes d'avancement) | Le seul cas où la règle GB **augmente** un buff (§3). |
| Dargo : forte résistance à l'accumulation élémentaire, il faut accumuler activement pour la surcharge | S (note Netmarble 14-110997, 19/11) | Un accumulateur (Kamish 8) est presque obligatoire : les 3 équipes slagate en ont un (Sian Halat, Christopher Reed, Meri Laine). |
| Éléments recommandés : Feu fixe ; en plus, par semaine : Ténèbres, Eau, Ténèbres, Vent | S (note 14-110997) | **Semaine du 03/12 = Feu + Ténèbres** : déduit du calendrier, **confirmé** par le titre de RaidenShadow « Trevas - Semana 3 » (xwvJCnBHrqU) et par les runs du top (Willian : Dark 205 + Fire 202). Le 26/11 était Feu + Eau, ce que montrent les runs (Eau et Feu). Effet chiffré d'un élément « recommandé » : non publié. |
| Durée d'un combat | non sourcée | Relevés de rotation du 26/11 : 205,5 s de vidéo (entrée et Results compris, `data/rotations/2026-11-26/_rapport.md`). 03/12 : 200 s pour pqw3q_sOO9U (bornes incertaines, `data/rotations/2026-12-03/_rapport.md`). Hypothèse maintenue : ≈ 3 min de combat. |

## 2. Convertir un % de dégâts en RC (M + E, refait le 04/12)
Points du 03/12 (dégâts du groupe, `data/runs/2026-12-03/gb.json` et titres) : 172 RC = 15,3 T (titre) ; 175 = 18,0 T ; 188 = 37,5 T ; 202 = 83,4 T (titre) ; 205 = 97,2 T ; 205 = 96,3 T (Ahmad1195, à vérifier).
Ajustement exponentiel sur ces 6 points : **+5,8 % de dégâts ≈ +1 RC** entre 172 et 205 RC, écart ≤ 1,4 % sur chaque point. Formule : **RC ≈ 172 + ln(dégâts / 15,3 T) / 0,056**.
Les 7 points du 26/11 (189 à 203 RC, Eau et Feu) tombent sur la même courbe à ≤ 3,5 % près : la conversion ne dépend ni de la semaine ni de l'élément (M, Dargo seulement). L'ancienne pente (+5,5 %, 26/11 seul) est remplacée.
Règle de lecture (E) : un levier qui donne +x % de dégâts au groupe vaut ≈ ln(1 + x) / 0,056 RC. +5 % ≈ +0,9 RC ; +10 % ≈ +1,7 RC ; +20 % ≈ +3,2 RC.
Limites : un buff qui touche une partie des dégâts (ex. : seulement SJW) vaut moins que son % ; hors de 172-205 RC, extrapolation.

## 2 bis. Ce que dit le classement du 03/12 (lu le 04/12)
| Joueur | Groupe(s) | Dégâts | Statut |
|---|---|---|---|
| Willian | Ténèbres 205 RC ; Feu 202 RC (même titre) | 97,2 T ; 83,4 T | 205 sûr (Results lu) ; 202 lu dans le titre |
| Ahmad1195 | 205 RC (élément non lu) | 96,3 T | à vérifier (titre ; RC cohérent avec les dégâts) |
| not rimuru play | Ténèbres 188 RC | 37,5 T | sûr (captures d'Alexis, 04/12) |
| RaidenShadow | Feu 175 RC ; Ténèbres 172 RC (autre vidéo) | 18,0 T ; 15,3 T | 175 sûr (captures d'Alexis) ; 172 lu dans le titre |
Ce que ça change (E sauf mention) :
1. **Ténèbres > Feu au sommet** : chez Willian, le groupe Ténèbres fait +16,5 % de dégâts (= +3 RC) de plus que le groupe Feu (M, titre). Cohérent avec slagate (Ténèbres « 205+ », Feu « 200+ »). Chez RaidenShadow c'est l'inverse (Feu +3 RC) : l'élément fort dépend du compte. Conseil par défaut : le meilleur groupe sur l'élément où le compte a son Buster et ses armes de SJW les plus montés.
2. **L'écart vient du compte, pas de la composition** : 205 contre 188 RC = ×2,6 de dégâts ; 205 contre 175 = ×5,4. Les leviers du §8 valent chacun +1 à +3 RC : ils départagent le haut du classement (Willian et Ahmad1195 à égalité), ils ne comblent pas 17 RC.
3. Total d'un joueur = somme de ses 2 groupes : Willian 407 possibles (Classements n'additionne pas encore deux runs lues dans des titres, `classements/2026-12-03-provisoire.md`).
4. Priorité de lecture des builds : Willian (2 groupes, top 1 sûr), puis not rimuru play et RaidenShadow (sûrs, mais 17 à 30 RC plus bas). Ahmad1195 seulement après vérification du 205.

## 3. Ce que chaque soutien garde ou perd en GB (S, valeurs A0 sauf mention)
| Chasseur (équipe slagate) | Perdu (porté par le soutien) | Gardé |
|---|---|---|
| **Thalia De Rossi** (Ténèbres A) | [Polline] noyau et compétences de base Ténèbres +15 %, 30 s ; surcharge Ténèbres de SJW +15 % | [Fioritura] (ultime, recharge 45 s) Ténèbres +20 % (A3 **+25 %**, 40 s) ; [Applauso] (compétence 2, recharge 12 s) SJW + Ténèbres taux crit +10 % / dégâts crit +20 % (A5 +25 / +40 %, 40 s) ; [Fatale] (attaque de noyau) dégâts subis +10 % (A5 **+20 %**, 40 s) ; [Venerata] ATQ **+20 %** permanent sur le Buster Ténèbres : **Agnes Rivera** est Buster élémentaire Ténèbres dans la même équipe (en BOT, sans Buster, l'effet était perdu) ; A2 Ténèbres +3 % par allié Ténèbres. |
| **Lee Bora** (Ténèbres B) | SJW ATQ / taux crit / dégâts crit **+12 %** (soutien, équipe 100 % Ténèbres) ; [Charme] du soutien | [Charme] subis **+15 %**, 30 s, aussi par son **passif** (attaque de noyau ou Tempête) ; cercle de la compétence 1 : Ténèbres +10 % aux chasseurs dedans, **210 s** (une pose couvre le combat si les IA restent dedans : E) ; A3 ATQ Ténèbres +5 % ×2, 30 s ; A4 dégâts subis de l'équipe −30 %. |
| **Esil Radiru** (Feu A) | SJW compétence d'arme Feu +20 %, 25 s ; [Point faible] Feu subis +10 % et subis +10 % | A2 ATQ +3 % **par allié Feu, sans plafond en GB** ; A4 pénétration +4 % par allié Feu, sans plafond. Avec 3 alliés Feu dans son équipe : +9 % / +12 % ; si les 6 du groupe comptent : **+18 % / +24 %** (E : le texte dit « par allié », le guide dit « passif = équipe seulement » ; à trancher sur une vidéo). |
| **Yuqi** (Feu B) | [Breakdance] (soutien) : compétences de base +10 %, Feu +10 %, dégâts sur Bris +30 %, 20 s | A5 [Breakdown] subis +20 %, Feu subis +25 %, 30 s ; [Afterglow] A5 compétences de base et ultime +30 %, dégâts crit +20 %, 30 s ; [FOREVER] dégâts +5 % ×3. |
| **Yoo Soohyun** (Feu B) | Bonus du soutien lié à la pénétration de SJW (18 %) | A2 Feu +12 % par allié Feu (×3 = +36 %, sur elle seule) ; A4 ATQ +10 % par allié Feu. |
| Jerim Yung (Feu A, soutien en Chair noble) | **absent de la base** (`hunters.json`) : impossible à chiffrer | message à Base de données |

Lecture (E) : en GB, **Thalia garde plus que Lee Bora** (Fioritura, Applauso, Fatale et Venerata passent par l'ultime, les compétences et le noyau), alors que le principal apport de Lee Bora à SJW (+12 % ×3 lignes) passe par le soutien. C'est l'inverse du constat BOT à A0 (§9 de la fiche BOT). Slagate les joue toutes les deux (A : Thalia, B : Lee Bora), ce qui est cohérent : le soutien Ténèbres de B n'a pas d'équivalent meilleur en base.

## 4. Les équipes de référence (S : slagate.com/en/bdg/60 et /61, maj 22/11/2026, lues le 03/12)
| Groupe | Équipe A | Équipe B | SJW |
|---|---|---|---|
| **Ténèbres, RC 205+** | Agnes Rivera (Flamme de Surtur), Sian Halat (Obsession de Kamish), Thalia De Rossi (Chair noble) | Harper (Arrogance glorieuse), Kang Taeshik (Poison bleu), Lee Bora (Chair noble) | Lune d'ombre + Clé de transfiguration ; Poison bleu 8 ; QTE Attaque surprise, Rafale, Foulée de l'ombre ; bénédictions Nous ne faisons qu'un, Réveil, Marche ou crève, Posture de fer |
| **Feu, RC 200+** | Liu Zhigang (Surtur), Jerim Yung (Chair noble), Esil Radiru (Arrogance) | Yoo Soohyun (Poison bleu), Christopher Reed (Kamish), Yuqi (Arrogance) ; alternative Gina | Rugissement + Courroux de Kamish ; Poison bleu 8 ; bénédictions Perception aiguisée, Réveil, Marche ou crève / Nous ne faisons qu'un, Toucher de l'exécuteur |
| Eau (semaine du 26/11), RC 200+ | Kang Taeshik, Meri Laine, Thalia | Elena Renault, Seorin, Go Gunhee (Gardien sacré) | page /bdg/62, maj 01/12 |

Chaque équipe suit la même grille que le BOT : 1 Buster ou Striker + 1 accumulateur en Kamish + 1 soutien en Chair noble, ou un Briseur en Arrogance glorieuse. Attention : la page Eau met Kang Taeshik et Thalia (Ténèbres) dans une équipe Eau ; à vérifier sur la page (erreur de saisie possible).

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
- **Exclu en GB** : QTE et soutiens des chasseurs (règle), ombres (non comptées dans le groupe, à vérifier : slagate n'en liste pas), successeur / rémanent (non listé par slagate, à vérifier), Esprit combatif (actif à 40 s d'après les règles du **BOT** ; en GB, règle non sourcée : si elle s'applique, il couvre ≈ 3/4 du combat, à vérifier).

## 7. Simulateur
**Pas testable aujourd'hui** : (1) en GB seul SJW est piloté, les 6 chasseurs sont des IA dont on ne connaît pas l'ordre des actions ; (2) aucune run GB n'a de build lu (`data/builds/2026-11-12/gb/` : 9 × `pas_de_build` ; rien pour le 03/12) ; rotations du 03/12 relevées (wJ6zC6RxXow : 35 événements ; pqw3q_sOO9U : 41 ; qXP0zbsJjxw : 0), toutes « chasseurs inconnus » et à vérifier ; (3) durée du combat non sourcée ; (4) le moteur actuel minimise un chrono, le GB maximise des dégâts en temps fixe. Extension spécifiée pour Code : `videos/_optim/SPEC_OPTIM.md` §8. La conversion §2 (5,8 % ≈ 1 RC, 13 points sur 2 semaines) servira de sortie (Δ RC au lieu de Δ s).

## 8. Pistes chiffrées (toutes E, à vérifier)
1. Groupe Ténèbres : garder Thalia en équipe A **avec Agnes Rivera** : Venerata (+20 % ATQ permanent sur Agnes, S) n'existe qu'avec un Buster Ténèbres. Sur les seuls dégâts d'Agnes (part inconnue), +20 % ATQ < +20 % dégâts.
2. Ne pas juger un soutien GB sur son soutien : Lee Bora perd +12 % ATQ/crit sur SJW. Si SJW fait l'essentiel des dégâts du groupe (« SJW DPS » chez slagate), c'est ≈ −1 à −2 RC face à un soutien dont le bonus passe par l'ultime (estimation grossière via §2, part de SJW non mesurée).
3. Groupe Feu : Esil Radiru vaut plus en GB qu'ailleurs (cumul sans plafond). Si les 6 alliés comptent : +9 % ATQ et +12 % pénétration de plus que le plafond normal pour son équipe (≈ +1,5 à +2 RC, E). Le groupe Feu étant 3 RC sous le Ténèbres chez Willian, c'est le groupe où un levier compte le plus pour le total.
4. Accumulateur : Dargo résiste à l'accumulation ; mesurer le temps passé en surcharge sur la meilleure vidéo GB (PC) : c'est le multiplicateur que Sian A2 (+20 %) et Christopher Reed (Touchdown +15 %, 90 s) attendent. Vidéo à utiliser : wJ6zC6RxXow (Willian, Ténèbres 205).
5. Égalité Willian / Ahmad1195 à 205 : 0,9 T d'écart (≈ 0,2 RC). Si le jeu départage au dégât, Willian passe devant ; règle de départage GB non sourcée (à vérifier, Classements).

Sources : guide Netmarble p. 138 (`game_rules.json`, vu 16/11) ; notes 14-110997 (19/11/2026) ; slagate.com/en/bdg/60, 61, 62 (lus 03/12/2026) ; `data/db/hunters.json` ; `data/runs/2026-11-26/gb.json` ; `data/runs/2026-12-03/gb.json` et titres YouTube (lus 04/12) ; slagate.com/en/bdg/60 (maj toujours 22/11, revérifié 04/12).
