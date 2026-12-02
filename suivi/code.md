# SUIVI — 8 Code — 2026-12-02 (fin session 25)
## Fait
- Archives : `suivi/archives/code_*.md`. SPEC_ETAPE1 v46/v46.1, SPEC_ETAPE2 v11-v19 (SJW par glyphe, pastille d'élément), gabarit vidéo v2-v3, post_x POC : codés. 586 tests OK.
- `pc.py` scindé : `pc_planif.py`, `pc_rejets.py`, `pc_rapport.py`, `pc_lecture.py` (lecture d'images, 01/12 ; pc.py 1680 lignes). Reste : `traiter_images` (~230 lignes), `lancer`.
- (01/12) Taux de sûr GB : `ecrans.resoudre_par_somme` (choix par la somme ; chiffre confondu corrigé si ≥ 2 images ; `gb.correction_somme`). SPEC_ETAPE1 v47 codée (Goal POC recalculé `poc_palier.recalculer_goal` ; somme GB exige RC ≥ 2 images ; note `boss non contrôlé`). 2026-11-26 recalculée : GB sûr 10 → 12, POC 0 de plus. Messages à Classements (§1).
- (01/12 22:21) Relance des builds 2026-11-12 sans images (anti-bot) : 25 « pas_de_build » ont écrasé 10 builds partiels (commit 7bf601c). Restaurés ; garde dans `builds.calculer` (sans image, un build partiel/complet n'est jamais remplacé ; `test_builds_conserves.py`).
- (02/12) **v48 pause anti-bot** (`pc_pause.py`, `pc.pause_antibot_h` = [0,6,12,24,36], `--ignorer-pause`, état `data/pc_pause_antibot.json`) : 1er échec = relance habituelle, ensuite plus aucun contact avec YouTube ; weekly hors ligne ; builds bloqués ; levée par un passage qui télécharge ou par `5_test_antibot.bat`. Pause posée jusqu'au 03/12 12:00 Paris. Message à Tâche planifiée (§7). `lancer_pc.bat` fait maintenant `git pull --rebase` AVANT Python (la relance de 20:30 du 02/12 tournait avec le code de la veille : la pause n'était pas encore chargée).
- Passages PC du 30/11 au 02/12 : tous bloqués par l'anti-bot depuis le 30/11 21:30 (0 vidéo) ; 01/12 23:30 sans trace ; en_cours 90 (38 PC), top 10 : 28 candidates ; gel de 2026-11-26 non acquis (0/2).
## En cours
- Vérifier au passage de 21:30 du 02/12 (ou le suivant) que la pause s'applique (bloc « Pause anti-bot » dans `data/runs/2026-11-26/_rapport_pc.md`). Si le PC contacte encore YouTube : le code du PC est ancien, lui faire faire `git pull origin main`.
- Après le 03/12 12:00 : `5_test_antibot.bat` (Alexis), puis `3_passage_complet.bat`, puis builds 2026-11-12 (`py -3 pipeline\pc.py builds --semaine 2026-11-12`) pour v12-v19 ; mesurer le taux de sûr de la nouvelle semaine (v47).
- Note `formation imposée` par OCR (armes POC, `composition.py`) ; `blancs_max` pour les noyaux BOT ; OCR coréen réel de l'écran de palier puis relire Pj6QzXQ81jQ (tesseract kor requis).
## À faire
- **Boîte §8 à traiter** : (a) Theorycraft : gabarit v4 clips verticaux (`videos/GABARIT.md` §5) dans `pipeline/video/rendu.py` et `script_md.py` : type `liste` (vertical seulement), plans de 2 à 4 s, mot-clé `kw` (≈ 96 px), `cta` d'outro ; test `videos/_exemples/bot/vertical_v4.json` ; le horizontal doit rester identique à `videos/2026-11-26/bot/video.json`. (b) Site : `pipeline/check_site_pw.py` + workflow (Playwright, `docs/SPEC_SITE.md` §6, rapport `site/_controle.md`, sortie 1 en cas d'échec), garder `check_site.py`.
- Poursuivre la scission de `pc.py` ; rendu mp4 complet et vertical à vérifier sur le PC (rsvg-convert, polices CJK).
- Messages en attente de réponse : Classements (§1 : v47 recalculée), Tâche planifiée (§7 : pause), Builds (§2), Prompt (scission), Réseaux (post_x POC).
## Besoin d'Alexis
- Rien avant le 03/12 12:00 (aucun .bat, aucun yt-dlp). Ensuite : `git pull origin main`, `outils-pc\5_test_antibot.bat` (Firefox ouvert sur YouTube, connecté) ; si OK : `outils-pc\3_passage_complet.bat`, puis les builds 2026-11-12.
## Demandes de modif du skill
(aucune)
