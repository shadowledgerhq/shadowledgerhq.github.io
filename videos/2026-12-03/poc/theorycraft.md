# Theorycraft POC — Ennio / Cthulli, paliers (semaine du 03/12/2026)

Fiche interne, rien de publiable. Rédigée le 03/12/2026 sans le PC ; revue le 04/12 ; **relue le 05/12/2026** contre `data/runs/2026-12-03/poc.json` (passage PC du 05/12 00:31) : une vidéo POC trouvée (§2), rien d'autre ne change. Étiquettes : **M** mesuré, **S** sourcé, **E** estimé (à vérifier).

## 1. Règles depuis la refonte du 19/11 (S : note Netmarble 14-110997)
| Règle | Conséquence |
|---|---|
| Paliers : vaincre le boss (PV à 0) ouvre le palier suivant ; **Ennio et Cthulli alternent** d'un palier à l'autre | Deux boss à préparer, pas un. Lequel tombe sur un palier donné : à relever (E : alternance pair / impair). |
| **Tous les éléments comptent comme faiblesse** | Plus d'élément imposé : chaque équipe prend son meilleur élément. Le bonus de faiblesse élémentaire (Kamish 8 : +20 % équipe ; Chair noble [Iron Body] +25 %) est **toujours actif** en POC. |
| **Équipes 1 et 2 partagent les PV du boss** (l'équipe 2 reprend où l'équipe 1 s'arrête) | Le score = PV retirés par les deux. L'ordre compte : l'équipe la plus forte en 1er ou en 2e ne change rien à la somme, sauf si le boss **change de phase** à un seuil de PV (non sourcé). |
| Rank Score = 1 000 000 × (palier − 1 + progression) | CONTEXTE §3. Classement : palier, puis Goal Progress, puis Rank Score. |
| Soutien de conquête (difficile) : effets choisis, cumulables sur les équipes 1 et 2 ; maîtrise de conquête calculée sur l'arme de SJW et l'avancement des chasseurs | `subjugation_support.json` = choix de la semaine du 12/11 (avant refonte) : effets actuels **à relire**. |
| Même chasseur interdit dans les 2 équipes ; même arme de SJW interdite deux fois (« Normal et Difficile ») | Guide p. 103, écrit avant la refonte : à vérifier sur les paliers. |

## 2. Ce qu'on a mesuré
- **03/12 : une seule vidéo POC** (relu le 05/12, `data/runs/2026-12-03/poc.json`) : The Phoenix Domain, DXwhRATQRrM, **palier 4 « clear »** lu dans la description (Rank Score 4 000 000 déduit), **à vérifier**, non classée. Palier très bas face aux paliers 17-19 vus avant (26/11, titres) : vidéo de démonstration probable, **pas un top** (E). Rotation relevée : 25 événements sur 122,5 s, chasseurs inconnus (`data/rotations/2026-12-03/_rapport.md`). Pas de classement POC de la semaine : la fiche reste théorique.
- Archives (semaines précédentes, règles seulement) : 26/11 : Willian palier 19, Nestix et SEOLHWA 18, Arise Nexus 17 ; 19/11 : trois joueurs au palier 17. **Tout vient des titres** (`a_verifier`, `data/runs/<semaine>/poc.json`) : ni Goal Progress ni Total Contribution lus.
- Builds : seulement 2 builds partiels du 12/11, **avant la refonte** (SNG, Willian : SJW Poison bleu 6/8 ; Chair noble, Arrogance glorieuse, Kamish ; ombres Beru, Beste, Greed ; Elena Renault, Meri Laine). Non transposables tels quels.
- Rotations POC du 26/11 : 43-46 événements sur ≈ 130 s, chasseurs inconnus.
- Slagate : équipes POC (slagate.com/ennio : Eau 60B+ Ennio, Feu 15B+ Ennio, Ténèbres 11B et Vent 14B Cthulli) datées d'il y a 1 à 2 mois, donc **d'avant la refonte** : références de composition, pas de score actuel.

## 3. Leviers propres au POC (inventaire, base complète)
| Levier | Statut | Pourquoi |
|---|---|---|
| Élément de chaque équipe | **variable, prioritaire** | Faiblesse partout : on choisit l'élément où le compte a les meilleurs chasseurs et 8 pièces. Deux éléments différents pour les 2 équipes (chasseurs distincts). |
| Kamish 8 sur l'accumulateur | variable | Faiblesse élémentaire équipe +20 % toujours active (S). |
| Chair noble 8 sur le soutien | variable | [Iron Body] faiblesse élémentaire +25 %, 45 s (S) : toujours actif en POC. |
| Soutien de conquête | variable | Ex. du 12/11 : ATQ/DEF/PV +20 %, dégâts sur surcharge +10 % (S, à mettre à jour). |
| Ombres, rémanent ou successeur | variable | Autorisés en POC (formation du guide). |
| QTE et soutiens des chasseurs | variable | Pas d'interdiction en POC (contrairement au GB). |
| Durée d'un essai | **inconnue** | « Limite de temps » sans valeur publiée. Les rotations relevées durent ≈ 130 s de vidéo le 26/11 et 122,5 s le 03/12 (bornes incertaines, E). |

## 4. Rotation et buffs (E)
Avec ≈ 2 min par équipe, la logique est celle du GB (buffs à relancer), pas celle du BOT (une pose suffit). Plafond de présence = durée / recharge :
- Ultimes (recharge 45 s) : 2 à 3 par essai ; un buff de 40 s par ultime (Thalia Fioritura A3) couvre ≤ 89 % du temps.
- Soutiens (recharge 25 s) : ≈ 5 par essai ; Chair noble [Gloire] (+20 %, 20 s, sur relais ou soutien) peut tenir ≈ 80 % du temps en relançant le soutien dès qu'il revient (20 / 25), 100 % avec un relais entre deux.
- Kamish 8 [Obsession brûlante] (+40 % compétences, 20 s, recharge 20 s) : se relance dès la surcharge suivante ; présence = part du temps où une surcharge tombe toutes les 20 s.
Rien de cela n'est vérifié sur une run POC : le relevé des actions du top 3 (PC) le dira.

## 5. Simulateur
**Non testable aujourd'hui** : aucun build ni chasseur identifié depuis la refonte, durée d'essai inconnue, et le moteur minimise un chrono alors que le POC maximise des PV retirés en temps fixe. Extension spécifiée pour Code : `videos/_optim/SPEC_OPTIM.md` §8 (sortie : Δ progression en % de palier).

## 6. Pistes (E)
1. Choisir l'élément de chaque équipe par compte, pas par boss : tous les éléments sont faibles.
2. Kamish 8 et Chair noble 8 gagnent de la valeur en POC (bonus de faiblesse toujours actif).
3. Willian est en tête en POC le 26/11 (palier 19, **titre seulement**, semaine archivée) et en GB le 03/12 (205 RC sûr) : ses builds sont la meilleure référence commune aux deux modes, à relire en premier (E : aucune run POC de Willian cette semaine).
4. Dès que le PC trouve des runs POC du 03/12 : lire palier, Goal Progress et Total Contribution du top 3, puis relever leurs builds. Le 26/11 n'est plus qu'une archive (règle d'Alexis du 03/12).

Sources : note Netmarble 14-110997 (19/11/2026) ; guide p. 103 (`game_rules.json` power-of-calamity) ; `data/runs/2026-11-19|26/poc.json` (archives) ; `data/runs/2026-12-03/poc.json` (relu 05/12) ; `data/builds/2026-11-12/poc/` ; slagate.com/ennio (lu le 03/12/2026) ; `data/db/artifact_sets.json`.
