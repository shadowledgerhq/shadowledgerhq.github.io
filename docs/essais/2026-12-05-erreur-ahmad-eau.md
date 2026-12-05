# Erreur du 05/12/2026 : Ahmad1195 « équipe Eau, peut-être du 26/11 »

**Faits.** `qXP0zbsJjxw` (Ahmad1195, 205 RC, titre « 96.3 T Dark team ») publiée le 03/12 à 07 h 38 (Paris), 6 h 38 après le reset. La fiche `videos/2026-12-03/gb/theorycraft.md` (commit dfa2598, 05/12) a écrit « équipe Eau au HUD… la run peut dater du 26/11 » et l'a retirée de l'ex aequo du rang 1. Alexis confirme (05/12) : vidéo de cette semaine, semaine Feu + Ténèbres. Depuis : Ténèbres 205 RC, 96,36 T vérifiés sur ses captures (fiche, commit 26217d4).

**Chaîne de l'erreur.**
1. `pipeline/elements_hud.py` classe la teinte moyenne des losanges du HUD. Plages de `config/etape1.json` : water [190, 250] et dark [255, 310] étaient **théoriques** (« NON VUS… [À CALIBRER] »). Le violet de Ténèbres mesure 247-252° (`docs/essais/ocr/qXP0zbsJjxw_*_gb_combat.jpg`) : il tombait dans « water ». Toutes les équipes Ténèbres du 03/12 ont été lues « water » (Ahmad1195, RaidenShadow « Trevas », SNG, Eden « Dark »).
2. Le pipeline a gardé la donnée brute (`_lectures.json`, `detail.elements_hud`) ; pour SNG il a même noté « élément du titre contredit par l'écran » : la règle « l'écran prime sur le titre » s'est appliquée à une lecture non calibrée.
3. La fiche (Claude) a recopié la donnée brute comme un fait (« équipe Eau au HUD »), sans « supposé », en ignorant le titre « Dark team ».
4. Second saut : « Eau n'est pas de cette semaine ⇒ run du 26/11 ». Aucune preuve (publiée bien après le seuil d'alerte de 3 h, boss Dargo à l'écran) ; le pipeline lui-même n'avait émis aucune alerte de semaine. Un indice faible a servi de base à un second, puis à un déclassement.

**Cause racine.** Une plage de couleur non calibrée a produit un élément présenté sans incertitude, et la fiche l'a pris pour un fait au lieu de le confronter au titre et aux éléments de la semaine.

**Garde-fous (05/12).** (a) Ténèbres recalé sur qXP0zbsJjxw ([245, 310], commit c05d052 d'un autre thread, avec `non_fiables_avant_relecture` pour les étiquettes déjà stockées) ; en plus, water en `non_calibres` : jamais rendu tant qu'un HUD Eau confirmé n'est pas mesuré. (b) Règle écrite : `docs/contexte/03-etape1-classements.md`. (c) `pipeline/check_fiches.py` + CI `check-fiches.yml` : refuse « autre semaine » pour une vidéo publiée après le reset sans « preuve : », et un élément « au HUD » sans « supposé ». Tests : `pipeline/tests/test_check_fiches.py`.

**Limites.** Les lectures déjà stockées (`_lectures.json` du 26/11 et du 03/12) gardent leurs « water » jusqu'à la prochaine relecture PC ; les « Eau » du 26/11 (semaine Feu + Eau) sont plausibles mais tout aussi non calibrées. Le contrôle des fiches est un filtre de mots : il ne remplace pas la relecture.
