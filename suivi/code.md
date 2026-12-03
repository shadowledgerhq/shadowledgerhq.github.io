# SUIVI — 8 Code — 2026-12-03 (session 28, message 1)
## Fait
- (03/12 soir) **v50 anti-bot** : cause = adresse du PC limitée depuis le 30/11 (429 sous-titres puis images, 0 vidéo du 01/12 au 03/12) et pause v48 qui rendait chaque passage vide. Pendant la pause : sonde `yt-dlp -F` (1 requête), sinon mode dégradé (miniatures i.ytimg.com, titres, classement) ; pause [0,2,6,12] h. GB : mots pt/es, `relire` recalcule les modes, tri1_version 20 (RaidenShadow 172/175). Message à Classements (§1, somme des runs de titre). 620 tests OK.
- (03/12) Mesure des animations (rotation v12 `mesure_animation`, `_animations_bot.json`, séries fines) + `pc.rattrapage_rotation` (liste `refaire` : top 3 BOT 12/11) ; l'optim lit les médianes mesurées. Message à Theorycraft (§3).
- Archives : `suivi/archives/code_*.md`. SPEC_ETAPE1 v46/v46.1, SPEC_ETAPE2 v11-v19 (SJW par glyphe, pastille d'élément), gabarit vidéo v2-v3, post_x POC : codés. 586 tests OK.
- `pc.py` scindé : `pc_planif.py`, `pc_rejets.py`, `pc_rapport.py`, `pc_lecture.py` (lecture d'images, 01/12 ; pc.py 1680 lignes). Reste : `traiter_images` (~230 lignes), `lancer`.
- (01/12) Taux de sûr GB : `ecrans.resoudre_par_somme` (choix par la somme ; chiffre confondu corrigé si ≥ 2 images ; `gb.correction_somme`). SPEC_ETAPE1 v47 codée (Goal POC recalculé `poc_palier.recalculer_goal` ; somme GB exige RC ≥ 2 images ; note `boss non contrôlé`). 2026-11-26 recalculée : GB sûr 10 → 12, POC 0 de plus. Messages à Classements (§1).
- (01/12 22:21) Relance des builds 2026-11-12 sans images (anti-bot) : 25 « pas_de_build » ont écrasé 10 builds partiels (commit 7bf601c). Restaurés ; garde dans `builds.calculer` (sans image, un build partiel/complet n'est jamais remplacé ; `test_builds_conserves.py`).
- (02/12) **v48 pause anti-bot** (`pc_pause.py`, `pc.pause_antibot_h` = [0,6,12,24,36], `--ignorer-pause`, état `data/pc_pause_antibot.json`) : 1er échec = relance habituelle, ensuite plus aucun contact avec YouTube ; weekly hors ligne ; builds bloqués ; levée par un passage qui télécharge ou par `5_test_antibot.bat`. Pause posée jusqu'au 03/12 12:00 Paris. Message à Tâche planifiée (§7). `lancer_pc.bat` fait maintenant `git pull --rebase` AVANT Python (la relance de 20:30 du 02/12 tournait avec le code de la veille : la pause n'était pas encore chargée).
- Passages PC du 30/11 au 02/12 : tous bloqués par l'anti-bot depuis le 30/11 21:30 (0 vidéo) ; 01/12 23:30 sans trace ; en_cours 90 (38 PC), top 10 : 28 candidates ; gel de 2026-11-26 non acquis (0/2).
- (03/12) Optim : Lee Bora A0 imposée (Δ médian −0,89 s vs Isla, non robuste) ; cible de buff nommée (« sjw »).
- (03/12) Optim : équipe Thalia imposée (Δ médian −0,33 s vs Isla, non robuste), alerte « modèle non fidèle » (< 80 %) ; réponse §3.
- (03/12) SPEC_OPTIM v2 codée : `pipeline/optim/` (opt_moteur, opt_calibrage, opt_recherche, opt_donnees, optim.py), `pipeline/config/optim.json`, `test_optim.py` ; résultats `videos/2026-11-26/bot/optim/` (à vérifier : validation X SLA −1,0 s) ; remplace la version non calibrée d’une session parallèle (inventaire des 36 leviers repris). `team` vertical borné au mot-clé. Réponse à Theorycraft (§3).
- (03/12) Partie theorycraft v5 : 5 défauts de `rendu.py` corrigés (tableau bilingue, secondes, barres dans la zone, successeur = puissance rémanente), `test_video_v5.py` ; réponse à Theorycraft (§3).
- (03/12) Zone sûre v4 : dézoom ×0,94 (Theorycraft §3) ; PC : bloc « Pause anti-bot » écrit à 22:38 le 02/12 (code à jour).
- (02/12, s.26) **Boîte §8 traitée** : gabarit v4 clips verticaux codé (`rendu.py` : `liste`, plans 2-4 s par punch-in, `kw`, `cta` ; `script_md.py` ; `test_video_v4.py` ; horizontal identique) ; contrôle Playwright codé (`check_site_pw.py`, `check-site.yml`, `site/_controle.md` ignoré/retiré du déploiement) : 2 échecs réels sur le site, signalés à Site (§5). Messages à Theorycraft (§3) et Site (§5).
- Passage PC 02/12 : blocs de 19:30 et 20:31 (ancien code, anti-bot, 0 vidéo) ; pas de bloc 21:30 à la lecture.
## En cours
- Vérifier au passage de 21:30 du 02/12 (ou le suivant) que la pause s'applique (bloc « Pause anti-bot » dans `data/runs/2026-11-26/_rapport_pc.md`). Si le PC contacte encore YouTube : le code du PC est ancien, lui faire faire `git pull origin main`.
- Après le 03/12 12:00 : `5_test_antibot.bat` (Alexis), puis `3_passage_complet.bat`, puis builds 2026-11-12 (`py -3 pipeline\pc.py builds --semaine 2026-11-12`) pour v12-v19 ; mesurer le taux de sûr de la nouvelle semaine (v47).
- Note `formation imposée` par OCR (armes POC, `composition.py`) ; `blancs_max` pour les noyaux BOT ; OCR coréen réel de l'écran de palier puis relire Pj6QzXQ81jQ (tesseract kor requis).
## À faire
- SPEC_OPTIM §8 (GB, POC) : à coder quand le PC aura relevé une run GB et une run POC avec chasseurs identifiés (aujourd'hui tous « inconnu »).
- (03/12, décision d'Alexis) Tout repart de la semaine 2026-12-03 : `refaire` vidé. Après le passage PC de 19:30 : lire `data/rotations/2026-12-03/_animations_bot.json`, vérifier la méthode, passer `optim.json > bot` sur 2026-12-03 (base = 1re run BOT relevée, sauf avis de Theorycraft) et relancer. Poursuivre la scission de `pc.py` ; rendu mp4 complet et vertical à vérifier sur le PC (rsvg-convert, polices CJK).
- Messages en attente de réponse : Theorycraft (§3), Site (§5), Classements (§1 : v47 recalculée), Tâche planifiée (§7 : pause), Builds (§2), Prompt (scission), Réseaux (post_x POC).
## Besoin d'Alexis
- Rien avant le 03/12 12:00 (aucun .bat, aucun yt-dlp). Ensuite : `git pull origin main`, `outils-pc\5_test_antibot.bat` (Firefox ouvert sur YouTube, connecté) ; si OK : `outils-pc\3_passage_complet.bat`, puis les builds 2026-11-12.
## Demandes de modif du skill
(aucune)
