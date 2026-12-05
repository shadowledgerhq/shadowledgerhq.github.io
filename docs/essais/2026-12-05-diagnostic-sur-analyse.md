# Taux de runs « sûres » : analyse et correctifs (05/12/2026, v56)

Sources : `data/runs/2026-12-03/` (état du dépôt à 22h50 UTC = 23h50 Paris), `_lectures.json`, `processed.json`, `docs/essais/ocr/`. Tableau chiffré généré par `python3 pipeline/diag_sur.py` : `2026-12-05-diagnostic-sur.md`. **Vérifié** = lu dans les données du dépôt ; **supposé** = déduit, à confirmer.

## 1. Avant les correctifs (vérifié)
GB 2 sûres sur 8, POC 0 sur 2, BOT 0 ligne. Les 2 « sûres » dépendaient de relevés d'Alexis (captures du 04/12) pour au moins une run : en pur automatique, c'était moins.

| Cause de blocage (lignes GB à vérifier = 6) | Lignes | Vidéos |
|---|---|---|
| Somme Player's Score + 6 Hunter Rank ≠ Final Score alors que RC et Final Score sont lus et recoupés (le RC n'entre pas dans cette somme) | 2 | Ahmad1195, Eden |
| 2e run non confirmée ou run provisoire d'une autre vidéo (titre seul, jamais lue) | 3 | Willian (202 RC : titre à 2 runs mal reconnu), SNG (run 195 : Final Score tronqué), Eden (autre vidéo qQnBHDN5Rts, 173 RC, titre seul) |
| Final Score illisible / tronqué (animation, 1 seule image) | 2 | SNG run 195, Black Thunder X |
| Écran Results vu sur 1 image seulement (vidéo à format non standard) | 1 | Black Thunder X |
| Run très faible (30 RC), pas de courbe de recoupement possible (dégâts < 1e11) | 1 | HS Retro Gaming |
| POC : titre seul, écran de palier jamais lu | 2 | SNG, The Phoenix Domain |

**Cause cachée (vérifié en rejouant le classement)** : le contrôle du boss (`controler_boss`) est inactif tant qu'il y a moins de 3 vidéos sûres avec un libellé de boss. Dès qu'on en promeut davantage, les lectures OCR bruitées du même boss (« Dargo, the Horn of the Azure Sea 7 a: », « C he Horn of the Azure Sea , Fi », « Dargo ») sont jugées différentes : « boss différent » repasse à vérifier des runs correctes (observé : not rimuru play rétrogradée). Sans correctif, chaque gain était annulé.

## 2. Vidéos GB sans aucune ligne (5 vidéos, vérifié dans `processed.json`)
- `G800ZYLetno` (es) et `dBlrS78-zmA` (ru) : le tri 3 n'a vu que l'écran de composition (le « Score » affiché y est le record du salon, pas un Results), noté à tort « libellés inconnus ». Écran Results non trouvé ; non diagnostiqué plus loin (**supposé** : vidéo sans écran de fin, ou fin coupée ; à confirmer en relisant avec images gardées).
- `q_wlEAQCaBA` : Short re-publié par RaidenShadow du même run 18T / 175 RC (**supposé** doublon d'une vidéo déjà classée, à traiter comme doublon).
- `qQnBHDN5Rts` : 2e vidéo d'Eden, titre seul (173 RC).
- `lGiP2VegAQo` (WERAD, 4 min 41) : passage 23h51 Paris : « écran Results non trouvé entre 183 et 213 s » (fenêtre guidée par le HUD à t = 120 s, chrono 77) puis « fin de vidéo lue de 269 à 280,5 s : 24 images, 0 lecture ». **Le trou de 213 s à 269 s n'est jamais cherché** et `results_lus` marque 183-213 comme lu même quand rien n'y est trouvé. Cause réelle non établie (**à vérifier** : écran Results entre 213 et 269 s, ou vidéo montée sans Results) : les images n'ont pas été gardées. Correctif : la vidéo est ajoutée à `pc.diagnostic_auto` et remise à lire au prochain passage ; ses images seront publiées dans `docs/essais/ocr`.

## 3. Correctifs implémentés (tests : `pipeline/tests/test_v56_sur.py`, suite complète verte : 776 réussis)
1. **Titre à 2 runs** (`tri1.rc_candidats_texte`, `preuves_gb.enrichir_titres`) : tous les RC du titre/description (« 206RC … 202RC ») comptent comme confirmation par le texte, plus seulement le premier ; les dégâts du titre (« 83.4T ») sont gardés. Les lectures déjà stockées sont rattrapées avec le titre de `_videos.json`.
2. **Somme GB discordante** (`preuves_gb.somme_tolerable`) : n'empêche plus la promotion du RC si le Final Score est identique sur ≥ 2 images ET (écart de somme ≤ 2 % = un chiffre mal lu, ou Final Score à 1 % des dégâts du titre). Les dégâts restent « non exacts ». Barre inchangée sinon : RC = titre/description ou ≥ 3 images + courbe RC/dégâts + aucune autre contradiction.
3. **Boss bruité** (`classement.boss_id` + `_boss_approchant`) : un libellé OCR partageant un long bloc commun avec un seul boss connu (ou le nom court « Dargo ») est ramené à ce boss ; inconnu = jamais deviné.

**Effet rejoué sur la semaine 2026-12-03 (vérifié, recalcul local)** : GB 4 sûres sur 8 (Willian 407, RaidenShadow 347, Ahmad1195 205, not rimuru play 188) au lieu de 2. Eden (178 RC) est promue sur la run mais la ligne reste à vérifier à cause de sa 2e vidéo non lue. Aucun élément nouveau n'est « lu » : les règles d'élément ne changent pas.

## 4. Deuxième lot (v56 bis, même jour)
Mesure sur la semaine 2026-12-03 (recalcul local) : GB sûres **2/8 → 4/8 (lot 1) → 5/8 (lot 2)**.
1. **Total du titre** (`preuves_gb.preuves_total_titre`) : vidéo de 2 runs dont une run a le Final Score illisible : RC lu sur ≥ 3 images + RC de l'autre run (stable, cohérent avec ses dégâts) = RC total du titre (« RC: 386 » = 195 + 191), plus borne basse des dégâts du HUD de fin compatible avec la courbe. SNG passe sûre (386). Sans HUD de fin, avec un total différent ou un RC vu sur < 3 images : reste à vérifier (tests).
2. **Balayage de rattrapage** (`pc_fin.balayage_requis`, `pc_lecture.balayer_results`) : si aucun Results GB avec RC n'a été lu après les fenêtres du HUD et la passe de fin, toute la vidéo est balayée à 1 image / 3 s (≈ 95 images pour WERAD) ; l'écran trouvé est lu comme d'habitude (1 image/s voisines, vote existant). Une seule fois par vidéo. Une fenêtre HUD sans Results n'est plus notée « lue » (`results_vides`, et le résumé du rapport ne dit plus « Results lu »). Non testable sur de vraies images ici : tests avec faux outils.
3. **Run dominée** (`classement._dominee`) : run provisoire du même groupe (élément connu) qu'une sûre, RC ≤ : n'invalide plus la ligne (cas des Shorts re-publiés). Élément inconnu : jamais écartée.
4. **Relectures en file** (`relectures_manuelles` v5, `diagnostic_auto`) : G800ZYLetno, dBlrS78-zmA, lGiP2VegAQo, qQnBHDN5Rts, CKnyudAGR8w, w-tQkCqCdhg, DXwhRATQRrM, traitées en dernier, images et textes publiés dans `docs/essais/ocr` (7 téléchargements étalés par le jeton YouTube).

## 5. Plan vers 100 % et ce qui restera irréductible
| Reste (semaine 03/12) | Ce qui manque | Action | Issue |
|---|---|---|---|
| Eden 178 (ligne à vérifier) | 2e vidéo qQnBHDN5Rts (173 RC, titre seul) jamais lue | relecture en file ; balayage | probable |
| Black Thunder X 189 | 1 seule image de Results, Final Score et Play Time illisibles (format non standard) | relecture avec images gardées | incertain ; **« sûr impossible » si l'écran n'est jamais lisible** |
| HS Retro 30 | RC très bas : la courbe RC/dégâts n'existe pas sous 1e11 de dégâts, aucun recoupement indépendant | aucune règle sûre sans calibrer la courbe sur des runs faibles | **irréductible en l'état** (sans effet sur le classement : 30 RC) |
| WERAD, G800ZYLetno, dBlrS78-zmA | écran Results jamais trouvé | balayage + images gardées | à confirmer au prochain passage |
| q_wlEAQCaBA | Short re-publié (probable) | run dominée ; sinon lue | résolu si doublon confirmé |
| POC SNG (16,8 M) et The Phoenix Domain (4 M) | écran de palier jamais lu (titre seul) | images gardées pour régler `poc_palier` | à étudier sur images (non faisable sans elles) |

Règle : une vidéo sans écran de fin lisible n'est jamais forcée ; elle est marquée **« sûr impossible : <raison> »** une fois la relecture avec images gardées faite.
