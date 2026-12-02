# SUIVI — 8 Code — 2026-12-01 (fin session 24)
## Fait
- Archives : `suivi/archives/code_*.md`. SPEC_ETAPE1 v46/v46.1 (écran POC coréen, WOBL), SPEC_ETAPE2 v11 (HOTM retiré), gabarit vidéo v2-v3, post_x POC : codés (s.22), 559 tests.
- (29/11, s.23) `pc.py` scindé : `pc_planif.py`, `pc_rejets.py`, `pc_rapport.py` (2201 → 2018 lignes), comportement inchangé. (01/12, s.25) lecture d'images extraite dans `pc_lecture.py` (`lire_*`, OCR, palier ; pc.py 1680 lignes, test_v37 patche aussi `pc_lecture.RACINE`). Reste : `traiter_images` (~230 lignes), `lancer`.
- (29/11) PC d'Alexis : ref git `origin/main` cassée réparée (`del .git\refs\remotes\origin\main` + `git fetch origin`) ; builds 2026-11-12 relancés (25 builds, 10 partiels, 15 sans build), poussés.
- (29/11) **SPEC_ETAPE2 v12-v16 codées** : glyphe SJW (HSV blanc/doré), pastille d'élément = filtre obligatoire (`icones.element_pastille`, `config.pastille`), masque `weapons_poc`, images `_non_vu`, GB téléchargé sans zones, `blancs_max` dans la trace (diagnostic noyaux BOT), `sjw_skills_facultatif` = true (note « compétences de SJW non lues »). `spec_version` = 16, 570 tests OK. Méthode actuelle : 3/14 tuiles de `verites_sjw_skills.json`, 0 fausse ; script `pipeline/diag_sjw_skills.py`.
- (29/11, s.24) **SPEC_ETAPE2 v17 codée** : `pipeline/sjw_glyphes.py` (famille = `parent_skill` + élément ; corrélation + aire normalisée + SIFT en z) ; `element_pastille` corrigée (composante la plus proche du coin, rayons dorés des QTE). Mesure : 12/14, 0 fausse, 4/4 forte ; seul 1 `skill_1` sur 3 lu. `sjw_skills_facultatif` = false, `spec_version` 17, 570 tests OK. Message à Builds (§2).
- (29/11, s.24) **SPEC_ETAPE2 v18 codée** : `sjw_skills_facultatif` = liste (`["skill_1","skill_2"]`), ultimate et QTE comptés, note « lue surtout par l'élément » (corr < 0,30 et < 30 points SIFT), test 29 remplacé. `spec_version` 18, 570 tests OK.
- (29/11, s.24) **SPEC_ETAPE2 v19 codée** : 32 vérités, 15 justes, 0 fausse ; skill_1/skill_2 4/21 → facultatifs inchangés. Pastille : taches > 60 % de la zone écartées (fausse sur znpyCNWml3I). `diag_sjw_skills.py` lit `recadrage`. `spec_version` 19.
- (30/11, s.24) Relance anti-bot depuis la fin du passage + report 30 min si verrou pris (tests). Bilan v39/v40 (POC 2026-11-26 : 0 lecture sûre sur 3, Goal Progress perd le chiffre de tête) et 28 rejets « mecharashi » (justes) : messages posés (§1, §7). Passages du 29/11 : 19:30 (19 vidéos, 103 min), 21:30 (0), 23:30 (24, top 10 couvert) ; gel 1/2.
- (01/12) Contrôle passages : 30/11 19:30 crash ImportError (pc_planif ancien sur le PC), 21:30 OK (18 vidéos), 23:30 écrit à 00:55 (gel 2/2 atteint puis 0/2 le 01/12 19:34). Message §7.
- (01/12) `lancer_pc.bat` : vérifie que `pc` s'importe (3 essais, pull entre les essais) avant le passage ; `git status` PC propre (pas de copie locale). Pistes anti-bot proposées à Alexis (cookies connectés, yt-dlp à jour, lots plus courts).
## En cours
- (02/12, s.25) v48 pause anti-bot (`pc_pause.py`, `pc.pause_antibot_h`, `--ignorer-pause`) ; pause posée jusqu'au 03/12 12:00 Paris (`data/pc_pause_antibot.json`) ; 586 tests OK. Après la pause : `5_test_antibot.bat` puis `3_passage_complet.bat` ; builds 2026-11-12 à refaire seulement alors.
- (01/12 22:30, s.25) Relance des builds 2026-11-12 sur le PC sans images (anti-bot : « yt-dlp code 1, cookies ») : 25 « pas_de_build » ont écrasé 10 builds partiels (commit 7bf601c). Restaurés depuis 385f3d6 ; garde `builds.calculer` : sans image, un build partiel/complet n'est plus remplacé (test_builds_conserves.py). À refaire quand l'adresse est libre.
- (01/12, s.25) SPEC v47 codée (Goal POC recalculé `poc_palier.recalculer_goal`, somme GB : RC ≥ 2 images, `boss non contrôlé`) ; 2026-11-26 recalculée : 0 sûr de plus (zl4 = 1 image sur 3). Prochain : mesurer sur la semaine du 03/12.
- (01/12, s.25) Taux de sûr GB : `ecrans.resoudre_par_somme` (choix par la somme, correction d'un chiffre confondu si ≥ 2 images ; `gb.correction_somme`) : +2 sûr sur 2026-11-26 ; message à Classements (décisions : confusions OK ? boss de `_boss.json` si illisible ?). POC : rien (0/11 sûr, écrans à relire).
- Builds relancés sur le PC pour prendre v12-v19 : voir « Besoin d'Alexis » ; lever `sjw_skills_facultatif` si besoin.
- Note `formation imposée` par OCR (armes POC) : à faire côté fournisseur (`composition.py`).
- Noyaux BOT jamais trouvés : lire `blancs_max` de la trace après la relance des builds.
- Gel de 2026-11-26 : critère n° 3 à 1/2 (23:30 couvert) ; vérifier le 03/12 après le weekly de 01:15. Attendre la réponse de Classements sur Goal Progress recalculé (BOITE §1).
- OCR coréen réel de l'écran de palier au 1er passage PC avec une vidéo POC coréenne, puis relire Pj6QzXQ81jQ (tesseract kor).
## À faire
- Poursuivre la scission de `pc.py` (`traiter_images`, `lancer`) ; rendu mp4 complet et vertical à vérifier sur le PC (rsvg-convert, polices CJK).
- Messages en attente de réponse : Classements (v46, v46.1), Prompt (scission), Builds (v12-v19, §2), Théorycraft (gabarit), Réseaux (post_x POC), Tâche planifiée (garde-fou ; git PC réparé, §7).
## Besoin d'Alexis
- Relancer `outils-pc\5_test_antibot.bat` (Firefox ouvert sur YouTube, connecté) puis `outils-pc\3_passage_complet.bat` ; puis relancer les builds 2026-11-12 (`git pull origin main & py -3 pipeline\pc.py builds --semaine 2026-11-12`) pour prendre v12-v19.
## Demandes de modif du skill
(aucune)
