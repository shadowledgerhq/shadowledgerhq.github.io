# Contexte SLA — 03 Étape 1, classements (§4)

### Étape 1 — Classements (automatisée)

1. **Recherche** : YouTube Data API v3, vidéos publiées depuis le dernier reset. Quota ≈ 100 recherches/jour : requêtes ciblées.
2. **Tri 1** : score dans le titre, la description ou les sous-titres (Whisper si commentaire oral). Score du titre = provisoire tant qu'il n'est pas confirmé à l'image.
3. **Tri 2** : score lisible sur la miniature (OCR).
4. **Tri 3** : images des 10 premières secondes et des 30 dernières, 1 image / 2 s (OCR).
5. **Tri 4** : vidéo entière, 1 image / 10 s (OCR).
6. Vidéo sans score après le tri 4 → liste `rejected` (identifiant + raison), jamais réanalysée.

Règles :
- **Joueur = chaîne YouTube** (`channel_id`) ; le pseudo en jeu n'est pas la clé (au BOT, il est seulement noté dans `player_ingame`). Une ligne par joueur, toutes vidéos de la semaine confondues.
- **Plusieurs vidéos du même joueur dans un mode (31/12)** : seule sa meilleure performance compte. Si une autre vidéo pas encore lue à l'écran annonce mieux (titre, description, miniature ; GB et BOT), la ligne passe `a_verifier` jusqu'à sa lecture.
- Shorts inclus ; lives et rediffusions de live exclus.
- POC (avant le 19/11/2026 seulement ; depuis : Rank Score, §3) et GB : somme des 2 meilleures runs distinctes, qui peuvent venir de **2 vidéos différentes** (POC : équipe 1 + équipe 2 ; GB : groupe 1 + groupe 2 ; jamais deux runs de la même équipe ou du même groupe). Une seule run `sur` : le joueur est **classé** (total = cette run, note « une seule run ») ; une 2e run trouvée plus tard dans la semaine, dans la même vidéo ou une autre, complète le total. Une seule run provisoire : `a_verifier`.
- POC et GB, groupe/équipe inconnu : les runs sont distinguées par leur **élément** (`runs_detail[i].element` : light / fire / water / wind / dark, ou `null`, avec `element_source`), lu sur les chasseurs à l'écran, sinon dans le titre. Deux groupes/équipes n'ont jamais de chasseur commun (un chasseur commun → `a_verifier`). L'Excel affiche l'élément au lieu de « Groupe/Équipe 1/2 ». (L'ancienne règle « le groupe n'est jamais déduit du titre » est levée.)
- Égalité : la vidéo publiée en premier passe devant (GB : d'abord la somme des dégâts).
- Score arrondi (« 2.1B ») : provisoire ; on garde la valeur exacte dès qu'elle est lue à l'image.
- Doublons : même run ré-uploadée ou postée en 2 langues → on garde la vidéo de la chaîne d'origine (la plus ancienne).
- Boss de la semaine **déduit des données** : libellé le plus fréquent parmi les runs sûres, à partir de 3 vidéos (`_boss.json`). Run avec un autre libellé → `a_verifier` ; libellé de la semaine précédente → `rejected`.
- Toutes régions et langues (OCR multilingue, formats 1.2B / 억 / 万). Écrans aux libellés inconnus : collectés par le pipeline.
- Champ `confiance` : `sur` ou `a_verifier`.
- **GB « sûr » (règle d'Alexis du 06/12/2026, cas SNG)** : pour CHAQUE run comptée, élément lu + RC confirmé + **dégâts exacts** = Final Score contrôlé par la somme `Player's Score` + 6 `Hunter Rank` (+ Successor) ou relevé par Alexis (`data/verifications_alexis.json`), ou (choix d'Alexis du 06/12, carte de décision ; reconfirmé « Garder la règle » par Alexis sur carte le 16/12/2026) Final Score de l'écran Results strictement identique sur ≥ 2 images, aucune autre valeur lue, sans somme fausse (note « exact : Final Score lu sur N images »). Dégâts absents, lus sur une seule image, somme fausse, du HUD, du titre ou du Personal Record → ligne `a_verifier`, note « dégâts exacts manquants run i/n : raison » (`classement.degats_exacts_gb`).
- **Lecture des chiffres du Results GB (06/12)** : en plus de tesseract, gabarits de la police du jeu (`pipeline/chiffres_gb.py`, appris sur des écrans dont la somme tombe juste : `pipeline/config/chiffres_gb/exemples.json`). Ce ne sont que des candidats : le Final Score n'est retenu que si une combinaison de valeurs réellement lues (tesseract ou gabarits, Successor compris) donne la somme exacte au chiffre près et que toutes les combinaisons exactes donnent le même Final Score (`ecrans.final_par_candidats`, note « somme exacte par gabarits de chiffres »). Images déjà gardées : `python3 pipeline/relire_gabarits.py --semaine S --ecrire` puis `classement.py`.
- **Chapitres de la description (06/12, Alexis)** : beaucoup de vidéos ont des chapitres (« 0:12 Dark Run », « 3:57 Dark Set »). L'étape 1 les garde dans `_videos.json` (`chapitres`, `scores.chapitres` : ≥ 2 lignes, croissants, 1er à 0:00) ; au tri 4 du PC, l'écran Results est cherché juste avant chaque changement de chapitre (`pc_lecture.departs_chapitres`, `gb.chapitres_avant_s` 30 s, sans départ avant 1 min ni si un Results est déjà lu autour). Aucune règle de fiabilité changée.
- Compteurs animés (RC, Final Score) : seule la valeur finale compte ; les valeurs croissantes lues avant sont des étapes de l'animation (note « compteur animé »).
- Seul l'écran RESULT donne un score sûr, **sans exception** (GB : le Personal Record identifie le groupe, il ne donne jamais le score classé).
- POC : le score retenu est « 이번 기록 » (score de cette run) de l'écran RESULT, **jamais** « 기존 기록 » (ancien record) ni le score de l'écran de composition.
- BOT : score = chrono de la dernière phase de l'écran `Results` (= chrono du bandeau du bas). Un seul classement (`bot.json`). Titre `S<n>-<w>` de la semaine précédente → `rejected` (`semaine_precedente`) ; vidéo BOT publiée pendant la semaine de calcul → `a_verifier`.
- Contrôles de cohérence :
  - POC : total = SJW + successeur + 3 chasseurs (avant le 19/11) ; depuis la refonte : Rank Score = 1e6 × (palier − 1 + progression) et progression = Team 1 % + Team 2 % (SPEC_ETAPE1 §9) ;
  - BOT : phases cumulées croissantes, dernière phase = chrono du bandeau = `Play Time` tronqué à la seconde ;
  - GB : `Player's Score` + les 6 `Hunter Rank` = `Final Score` (écran Results).
- Vidéo publiée moins de 3 h après le reset : note d'alerte « semaine précédente ? », jamais un rejet.
- **Indices tirés d'une image (règle du 05/12/2026, erreur Ahmad1195)** : un élément lu sur une couleur ou une icône (losanges du HUD, etc.) est toujours écrit « supposé <élément> » tant qu'il n'est pas confirmé par les éléments recommandés du boss de la semaine ou par le titre ; s'il contredit le titre, on soupçonne d'abord la lecture. Une plage de couleur jamais mesurée sur une image confirmée ne rend aucun élément (`elements_hud.non_calibres`).
- **Jamais de déclassement sur un seul indice** : « autre semaine » exige une preuve d'écran (boss ou date lus sur le Results) ; une vidéo publiée après le reset est de la semaine par défaut. Un indice faible n'est jamais la base d'un second (élément supposé ⇒ « semaine supposée » interdit). Contrôle : `python3 pipeline/check_fiches.py` (aussi en CI).
- Légendes ajoutées par l'auteur de la vidéo (titre, texte incrusté) : au mieux un score provisoire, à confirmer sur l'écran RESULT.
- *Décisions d'Alexis à partir du 13/11/2026 (discussion 1 — Classements).* Détail complet : `docs/SPEC_ETAPE1.md` du dépôt (état actuel, fait foi ; historique dans `docs/archives/`).

- 23/12 (Alexis), GB « 1 ou 2 runs » : signaux recoupés (écrans Results distincts, RC total ou somme de dégâts du titre, éléments du titre et des chapitres, `pipeline/nb_runs.py`). Une 2e run annoncée mais non lue, ou un total qui ne tombe pas juste, rend la ligne « à vérifier » et relance la lecture (`data/priorite_auto.json`). Un élément tiré des chapitres sépare les runs mais ne suffit jamais à « sûr ».
