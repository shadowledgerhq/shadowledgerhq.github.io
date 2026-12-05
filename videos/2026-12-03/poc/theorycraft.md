# Theorycraft POC — Ennio / Cthulli, paliers (semaine du 03/12/2026)

Fiche interne, rien de publiable. Rédigée le 03/12, revue le 04/12, **refaite le 05/12/2026 à 16 h (Paris)** contre `data/runs/2026-12-03/poc.json` et `_videos.json` (passages PC jusqu'au 05/12), slagate.com/ennio (relu le 05/12) et `data/db/artifact_sets.json`. Étiquettes strictes :
- **V vérifié** : source officielle ou mesure sûre, citée et datée ;
- **S supposé** : lu sur un titre, une description ou une image, ou texte officiel possiblement périmé ; non confirmé ;
- **E estimation** : raisonnement de notre part, aucune source. **Aucun gain n'est chiffré** faute de source.

## 0. Ce qui manque (bloquant pour une vraie fiche)
1. **Aucune run POC lue à l'écran** cette semaine : palier, Goal Progress, Total Contribution et éléments viennent des **titres** (S). Il faut l'écran Results de SNG (w-tQkCqCdhg) et d'autres joueurs.
2. **Une seule vidéo POC réelle** (SNG). La 2e vidéo classée POC n'en est probablement pas une (§2). Pas de top 3 possible.
3. **Aucun build POC depuis la refonte du 19/11** : `data/builds/` ne contient que le 12/11. Builds SNG à relever (pipeline PC, étape 2).
4. **Chasseurs inconnus** dans les 2 rotations relevées ; durée d'un essai non publiée.
5. **Valeurs des sets d'artefacts** : dernier texte officiel le 09/04/2026, rééquilibrages annoncés ensuite sans valeurs (§3).
6. **Ordre Ennio / Cthulli** d'un palier à l'autre : non relevé.

## 1. Règles depuis la refonte du 19/11
| Règle | Statut | Conséquence |
|---|---|---|
| Paliers : vaincre le boss ouvre le palier suivant | V (note Netmarble 14-110997, 19/11/2026) | Le score monte par paliers entiers. |
| Ennio et Cthulli alternent | V pour l'alternance (même note) ; **ordre par palier : inconnu** | Deux boss à préparer. Cette semaine, SNG affronte **Ennio au palier 17** (S : titre). |
| **Tous les éléments comptent comme faiblesse** | V (même note) | Plus d'élément imposé en POC. Les éléments **Feu + Ténèbres** confirmés le 05/12 sont ceux du **GB**, pas du POC. |
| Équipes 1 et 2 partagent les PV du boss | V (même note) | Score = PV retirés par les deux équipes. Effet d'un changement de phase sur l'ordre des équipes : non sourcé. |
| Rank Score = 1 000 000 × (palier − 1 + progression) ; classement : palier, Goal Progress, Rank Score | V (décision d'Alexis 28/11, `docs/contexte/02-modes.md`) | — |
| Même chasseur interdit dans 2 équipes ; même arme de SJW interdite deux fois en Difficile | V avant refonte (guide p. 103, `game_rules.json`) ; **non revérifié** sur les paliers | — |
| Soutien de conquête : effets cumulables sur les 2 équipes ; maîtrise selon l'arme de SJW et l'avancement des chasseurs | V (guide p. 103) | Effets actifs de la semaine : non relus (`subjugation_support.json` date du 12/11). |

## 2. Ce qu'on a cette semaine
| Vidéo | Ce qu'on sait | Statut |
|---|---|---|
| **SNG**, w-tQkCqCdhg, publiée le 05/12 00:15 (Paris), donc après le reset | Titre : « ENNIO Tier 17 \| 80% \| Fire🔥Water🌊 » → palier 17, 80 %, Rank Score 16 800 000 ; équipes Feu et Eau (titre) | S (titre seul, `confidence: a_verifier`) |
| SNG, rotation | 1 run détectée : 46 événements sur 130 s, chasseurs inconnus, « essais précédents » (vidéo de 6 min : la 2e équipe n'est pas découpée) | S (`data/rotations/2026-12-03/poc/w-tQkCqCdhg.json`) |
| The Phoenix Domain, DXwhRATQRrM | Titre : « 53 SECOND Tier 4 **Igris** Clear! … \| **Deep Containment Zone** ». Deep Containment Zone est un autre contenu avec Igris pour boss (plusieurs vidéos YouTube du même nom, recherche du 05/12) ; les boss POC sont Ennio et Cthulli. | **Probablement pas du POC** (S, deux indices du titre). Signalé au chat central pour le thread classements ; je ne le retire pas moi-même. |

- Cohérence (S) : Feu et Eau sur Ennio, comme SNG, sont aussi les deux équipes Ennio de slagate.com/ennio (Eau « 60B+ » : SJW, Seorin, Meri Laine, Elena Renault ; Feu « 15B+, no Velvet » : SJW, Jerim Yung, Liu Zhigang, Christopher Reed). Ces fiches slagate sont modifiées « il y a environ 1 mois », donc **d'avant la refonte** : compositions de référence, pas de score actuel.
- Slagate Cthulli (même page, « il y a 2 mois ») : Ténèbres 11B (SJW, Son Kihoon, Sian Halat, Lee Bora), Vent 14B (SJW, Han Se-Mi, Sugimoto Reiji, Goto Ryuji).
- Archives (règles seulement, plus le sujet) : 26/11 paliers 17-19 et 19/11 palier 17, tous lus sur les titres. Builds partiels du 12/11 (SNG, Willian), d'avant la refonte.

## 3. Leviers propres au POC
| Levier | Statut | Détail et source |
|---|---|---|
| Élément de chaque équipe | V : tout élément est une faiblesse (note 14-110997) ; E : prendre l'élément où le compte est le plus fort | Deux équipes = deux éléments, car chasseurs distincts. SNG : Feu + Eau sur Ennio (S, titre). |
| Obsession de Kamish 8 | S | « Elemental Weakness damage +20 % » pour l'utilisateur et l'équipe, **seulement si porté par SJW ou un chasseur Elemental Stacker** ; texte officiel du 09/04/2026 (forum Netmarble 32/103975) repris par le wiki. Comme tout élément est une faiblesse, ce bonus s'applique en POC (E, déduit des deux textes). |
| Chair noble 8 [Iron Body] | S | Faiblesse élémentaire +25 % équipe, 45 s, déclenché par compétence de base ou ultime ; [Glory] dégâts +20 %, 20 s, sur relais, soutien ou ultime (même source). |
| Soutien de conquête | V (existe) ; effets de la semaine inconnus | Choix du 12/11 : ATQ/DEF/PV +20 %, dégâts sur surcharge +10 % (périmé). |
| Ombres, rémanent ou successeur | V (guide p. 103) | Autorisés dans chaque équipe. |
| Durée d'un essai | **inconnue** | « Limite de temps » sans valeur publiée. Les runs découpées durent 122,5 et 130 s de vidéo (S, bornes incertaines). |

Valeurs des sets : Netmarble a annoncé des rééquilibrages de sets les 04/06, 02/07, 30/07, 17/09 et 22/10/2026 sans tout chiffrer (`patch_adjustments_unknown`). Les +20 % et +25 % restent **S** tant qu'un texte du jeu actuel ne les confirme pas.

## 4. Rotation et buffs (E, rien de mesuré)
Avec ≈ 2 min par équipe (S), la logique est celle du GB (buffs à relancer), pas celle du BOT. Plafond de présence d'un buff = durée / recharge :
- [Iron Body] 45 s : 2 à 3 poses par essai suffisent à couvrir l'essai si une compétence de base ou un ultime tombe dès le début.
- [Glory] 20 s, sans recharge depuis le 09/04 : couvrable en continu avec un relais ou un soutien toutes les 20 s.
- Kamish [Burning Obsession] 20 s, recharge 20 s : présence = part du temps où une surcharge tombe toutes les 20 s.
Aucun de ces taux n'est mesuré sur une run POC : il faut les chasseurs identifiés dans la rotation de SNG.

## 5. Simulateur
**Non testable** : aucun build ni chasseur identifié depuis la refonte, durée d'essai inconnue, et le moteur minimise un chrono alors que le POC maximise des PV retirés en temps fixe. Extension spécifiée : `videos/_optim/SPEC_OPTIM.md` §8.

## 6. Pistes (E)
1. Ennio : partir de Feu + Eau (SNG, titre ; compositions slagate d'avant la refonte), sans le présenter comme la meilleure combinaison tant qu'un seul joueur est lu.
2. Kamish 8 et Chair noble 8 : leur bonus de faiblesse s'applique quel que soit l'élément. À confirmer sur les builds de SNG avant d'en faire une recommandation.
3. Priorité de relevé : écran Results et builds de SNG (w-tQkCqCdhg, 2 équipes), puis toute autre vidéo POC Ennio palier ≥ 17 trouvée par le PC.

Sources : note Netmarble 14-110997 (19/11/2026) ; forum Netmarble 32/103975 (09/04/2026) via `data/db/artifact_sets.json` ; guide p. 103 (`game_rules.json`) ; `data/runs/2026-12-03/poc.json`, `_videos.json` (relus le 05/12) ; `data/rotations/2026-12-03/poc/` ; slagate.com/ennio (relu le 05/12/2026) ; recherche web « Deep Containment Zone Igris » (05/12/2026).
