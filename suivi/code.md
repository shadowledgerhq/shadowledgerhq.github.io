# SUIVI — 8 Code — 2026-11-29 (fin session 23)
## Fait
- Archives : `suivi/archives/code_*.md`. SPEC_ETAPE1 v46/v46.1 (écran POC coréen, WOBL), SPEC_ETAPE2 v11 (HOTM retiré), gabarit vidéo v2-v3, post_x POC : codés (s.22), 559 tests.
- (29/11, s.23) `pc.py` scindé : `pc_planif.py`, `pc_rejets.py`, `pc_rapport.py` (2201 → 2018 lignes), comportement inchangé. Reste : lecture d'images (`traiter_images`, `lire_*`), `lancer`.
- (29/11) PC d'Alexis : ref git `origin/main` cassée réparée (`del .git\refs\remotes\origin\main` + `git fetch origin`) ; builds 2026-11-12 relancés (25 builds, 10 partiels, 15 sans build), poussés.
- (29/11) **SPEC_ETAPE2 v12-v16 codées** : glyphe SJW (HSV blanc/doré), pastille d'élément = filtre obligatoire (`icones.element_pastille`, `config.pastille`), masque `weapons_poc`, images `_non_vu`, GB téléchargé sans zones, `blancs_max` dans la trace (diagnostic noyaux BOT), `sjw_skills_facultatif` = true (note « compétences de SJW non lues »). `spec_version` = 16, 570 tests OK. Méthode actuelle : 3/14 tuiles de `verites_sjw_skills.json`, 0 fausse ; script `pipeline/diag_sjw_skills.py`.
## En cours
- **SPEC_ETAPE2 v17 à coder** (BOITE §8, Builds) : la banque est juste (ultimes = même dessin) ; méthode : familles de glyphes (icônes au même dessin regroupées banque contre banque), reconnaissance de la famille (glyphes recadrés à leur boîte des 2 côtés, petites composantes et excentrées retirées), puis variante par la pastille ; pastille grise → `null` + note de famille ; QTE seuil 0,54 si zéro fausse sur les 14. Critère : ≥ 80 % des 14, les 3 « forte », zéro fausse ; alors `sjw_skills_facultatif` = false. `spec_version` = 17.
- Note `formation imposée` par OCR (armes POC) : à faire côté fournisseur (`composition.py`).
- Noyaux BOT jamais trouvés : lire `blancs_max` de la trace après la relance des builds.
- Passage PC du 29/11 19:30 : lire `data/runs/2026-11-26/_rapport_pc.md` (garde-fou GitHub, relance à mi-chemin, durée < 100 min ?). Top 10 de 2026-11-26 : 8 candidates restantes ; quand couvert : bilan v39/v40 (BOITE §1) + 28 rejets « mecharashi » de 2026-11-12.
- Gel de 2026-11-26 le 03/12 après le weekly de 01:15 (`pc.geler` = true).
- OCR coréen réel de l'écran de palier au 1er passage PC avec une vidéo POC coréenne, puis relire Pj6QzXQ81jQ (tesseract kor).
## À faire
- Poursuivre la scission de `pc.py` ; rendu mp4 complet et vertical à vérifier sur le PC (rsvg-convert, polices CJK).
- Messages en attente de réponse : Classements (v46, v46.1), Prompt (scission), Builds (v12-v16, §2), Théorycraft (gabarit), Réseaux (post_x POC), Tâche planifiée (garde-fou ; git PC réparé, §7).
## Besoin d'Alexis
- Relancer `outils-pc\5_test_antibot.bat` (Firefox ouvert sur YouTube, connecté) puis `outils-pc\3_passage_complet.bat` ; puis relancer les builds 2026-11-12 (`git pull origin main & py -3 pipeline\pc.py builds --semaine 2026-11-12`) pour prendre v12-v16.
## Demandes de modif du skill
(aucune)
