# Installation du script PC (Windows)

> Plusieurs PC (perso, lycée, boulot) : voir `docs/GUIDE_3_PC.md`.

Le script `pipeline/pc.py` tourne sur le PC d'Alexis : sous-titres (yt-dlp), Whisper (facultatif), tris 3-4 (images : yt-dlp + ffmpeg + tesseract), classement, puis `git push`. Premier essai Windows le 13/11 (Python 3.15.2, Tesseract 5.5.3, ffmpeg 9.0.2) : corrections du 14/11 ci-dessous, **à re-tester**.

## Une seule fois
1. Installer Python (3.12 ou plus récent ; python.org, cocher « Add to PATH »), puis dans une invite de commandes : `py -3 -m pip install tzdata "yt-dlp[default,curl-cffi]"`.
   - **PATH de yt-dlp** : `pip` place `yt-dlp.exe` dans le dossier `Scripts` de Python, qui n'est pas dans le PATH. Avec Python 3.15 : ajouter `%LOCALAPPDATA%\Python\pythoncore-3.15-64\Scripts` au PATH (Paramètres → Système → Informations système → Paramètres système avancés → Variables d'environnement → `Path` de l'utilisateur → Nouveau), puis ouvrir une **nouvelle** invite de commandes. Test : `yt-dlp --version`.
2. Installer Git for Windows, ffmpeg (`winget install Gyan.FFmpeg`) et Tesseract (`winget install UB-Mannheim.TesseractOCR`).
   - **Installateur Tesseract** : à l'étape « Choose Components », déplier **Additional language data** et cocher **Korean** et **Japanese** (l'anglais est déjà là).
   - **PATH de Tesseract** : l'installateur ne l'ajoute pas. Ajouter `C:\Program Files\Tesseract-OCR` au PATH (même procédure que ci-dessus), nouvelle invite, puis `tesseract --list-langs` doit montrer eng, kor, jpn.
   - Se connecter à GitHub (Git Credential Manager le propose au premier `git push`).
3. Cloner le dépôt : `git clone https://github.com/shadowledgerhq/shadowledgerhq.github.io.git`
4. Essai à blanc (ne pousse rien) : `py -3 pipeline\pc.py daily --no-git --max 2` (voir « Tris 3-4 »).
**Raccourci (étapes 5 et 6) : double-cliquer sur `pipeline\pc\installer.bat`** (remise à zéro de `data`, `git pull`, création des tâches, passage de test, message « tâches créées, prochain passage : … »). Non testé sous Windows.
5. Avant de créer les tâches : `git checkout -- data` (jette les résultats des essais `--no-git`, sinon le premier `git pull` automatique échoue), puis `git pull origin main`.
6. Créer les tâches : PowerShell, dans le dossier du dépôt : `powershell -ExecutionPolicy Bypass -File pipeline\pc\installer_taches.ps1` (la commande affiche l'heure du prochain passage de chaque tâche).
   - quotidien 19:30, répété à 21:30 et 23:30 (choix d'Alexis ; `outils-pc\7_horaire_19h30_21h30_23h30.bat` pour l'appliquer ; le passage GitHub est à 18h (avant l'allumage du PC ; Actions peut avoir 45 min de retard) ; si GitHub a plus de 30 min de retard le passage de 19:30 est reporté ; le PC reporte et relance 2 fois à 30 min si GitHub n'a pas fini), hebdomadaire jeudi 01:15, « exécuter dès que possible si l'heure est manquée » ;
   - journal : `logs\pc.log` (non versionné).

## Après la création des tâches
- **Passage bloqué (« anti-bot YouTube », 0 vidéo traitée) → lancer `outils-pc\5_test_antibot.bat`** (met yt-dlp à jour, trouve les réglages qui passent, les enregistre dans `pc_local.json`), puis `outils-pc\3_passage_complet.bat`.
- Test immédiat : PowerShell, `Start-ScheduledTask -TaskName 'ShadowLedger PC quotidien'`, puis ouvrir `logs\pc.log` (le passage dure quelques minutes à une heure ; il affiche une ligne par vidéo). Un passage manuel ne se lance pas deux fois en même temps.
- Les tâches tournent **session ouverte**, sous ton compte (Git, yt-dlp, Tesseract). PC éteint ou verrouillé à 19h30 : le passage part dès que possible. PC en veille jeudi à 01h15 : il ne se réveille pas tout seul.
- Chaque passage fait `git pull`, traite les vidéos, puis `git push` des seuls fichiers `data/`. En cas de conflit ou d'erreur réseau, il s'arrête, l'écrit dans `logs\pc.log` (« ERREUR git ») et reprend au passage suivant.
- Le gel de la semaine (`pc.geler`) reste désactivé (`false`) tant que la discussion 1 n'a pas validé l'OCR : le passage du jeudi traite les vidéos mais ne gèle pas.
- Pour arrêter : `Unregister-ScheduledTask -TaskName 'ShadowLedger PC*' -Confirm:$false`.

## Test des zones GB sur 6 vidéos (essai)
Pour vérifier la résolution, l'écran Results et l'écart `Points` HUD / `Final Score` sur plusieurs vidéos, puis envoyer les images et textes sur GitHub :
```
rmdir /s /q logs\ocr
py -3 pipeline\pc.py daily --no-git --video T5dR6iJAn-Y --video Oj_-5x6700s --video vYtRCpFtSOk --video MJ2iz5TFmvM --video nh2D7xZ7dOQ --video awb-GlVIa7Q --refaire --publier-essai
```
Puis, pour tester une résolution 1080p, sur une seule vidéo : `py -3 pipeline\pc.py daily --no-git --video nh2D7xZ7dOQ --resolution 1080 --refaire --publier-essai`. Le bilan est écrit dans `docs/essais/ocr/_resume_6videos.json` (et `_resume_1video_1080p.json`) : formats proposés, taille de l'image lue, écrans Results, écart HUD, lignes `gb.json`. Compter 15 à 30 minutes.

## Whisper (facultatif, lent)
`py -3 -m pip install openai-whisper`, puis dans `pipeline/config/etape1.json` : `"pc": {"whisper_cmd": "whisper", …}` et lancer avec `--whisper`. Seules les vidéos de 15 minutes ou moins, sans sous-titres ni score, sont transcrites.

## Tris 3-4 (images)
- Tri 3 : 10 premières et 30 dernières secondes, 1 image / 2 s ; tri 4 (seulement si le tri 3 ne suffit pas) : vidéo entière, 1 image / 10 s. Vidéos de 30 min maximum. **La vidéo est téléchargée en 1080p maximum** (la meilleure résolution proposée jusqu'à 1080p) dans un dossier temporaire, puis supprimée : tri 3 et recherche de l'écran Results de Guild Boss en pleine résolution, tri 4 réduit à 720p. L'OCR de l'image entière est fait sur une copie réduite à 1600 px de large ; les zones ciblées (Results, Personal Record) sont lues sur l'image d'origine. `--resolution N` force une autre hauteur maximale.
- **`--max N` limite maintenant les sous-titres ET les images** (N vidéos de chaque). Sans `--max` : 300 vidéos de sous-titres et 15 d'images par passage (`pc.max_videos`, `pc.images.max_videos` dans `pipeline/config/etape1.json`).
- **Progression** : une ligne par vidéo (`[3/15] <id> « titre » : images`), puis le détail du tri (images, écrans lus, images trop lentes, durée). Dans une tâche planifiée, tout va dans `logs\pc.log`.
- **Enregistrement après chaque vidéo** : `_lectures.json` et `processed.json` sont écrits à chaque vidéo. Arrêt (Ctrl+C, PC éteint) = seule la vidéo en cours est perdue.
- **OCR plus rapide** :
  - langues selon le mode de la vidéo (BOT et GB : `eng` ; POC et HOTM : `kor+eng`) ;
  - tri 3 : OCR complet de **toutes** les images (10 premières et 30 dernières secondes) ; tri 4 : lecture rapide d'abord (image réduite à 960 px, `--psm 11`, 40 s maximum), puis lecture complète **seulement** si le texte ressemble à un écran RESULT ;
  - Guild Boss : quand le HUD montre un chrono de 15 s ou moins, les 30 secondes suivantes sont lues à 1 image/s jusqu'à l'écran `Results` ;
  - images identiques lues une seule fois ; image trop lente (90 s) ignorée, le passage continue ;
  - budget par vidéo (15 min : au-delà la vidéo est reprise au passage suivant, 2 essais puis abandon) et par passage (180 min) ;
  - `OMP_THREAD_LIMIT=1` pour tesseract (le multithread d'OpenMP le ralentit sous Windows).
  Réglages : `pc.images.*` et `pc.budget_minutes`. **Non mesuré sur vos images** : si c'est encore trop lent, `--garder-ocr` écrit le texte lu dans `logs\ocr\` pour voir ce qui est lu.
- **Blocage anti-bot de YouTube** (message `-do-i-pass-cookies-to-yt-dlp` / « Sign in to confirm you're not a bot ») : traité comme un 429, le lot s'arrête au premier blocage. Attendre 1 à 2 h sans lancer yt-dlp, puis relancer. Si ça persiste : `pc.yt_dlp_options` = `["--cookies-from-browser", "firefox"]` (Firefox seulement ; passe par ta session Google : préférer un compte secondaire).
- **Erreur 429 de YouTube** : pause de 5 s entre les vidéos (`pc.pause_s`). En cas de 429, le passage s'arrête pour les sous-titres (ou les images), la vidéo n'est pas marquée et sera reprise au passage suivant. Si ça persiste : dans `pipeline/config/etape1.json`, mettre `"yt_dlp_options": ["--impersonate", "chrome"]` dans `pc` (demande `yt-dlp[default,curl-cffi]`).
- Les valeurs lues sont contrôlées (somme des phases, Final Score, Total Rage Count…) ; sans contrôle réussi, la lecture reste « à vérifier ». L'OCR lit l'**image entière** : les recadrages par zone attendent les images de référence.
- **Diagnostic partagé** : `--publier-essai` (comme `--garder-ocr`, puis copie les 6 images les mieux lues, en JPEG, et leurs textes dans `docs/essais/ocr/` et les pousse sur GitHub). `--video <id>` limite le passage à une vidéo ; ajouter `--refaire` pour la retraiter même si elle est déjà faite.
- Essai conseillé : `py -3 pipeline\pc.py daily --no-git --max 2 --garder-ocr`, puis lire `data/runs/<semaine>/_lectures.json`.

## Gel de la semaine
`pc.geler` reste `false` tant que l'OCR n'a pas été vérifié sur de vraies captures. Une fois `true` : le passage hebdomadaire gèle la semaine, rejette (`pas_de_score`) les vidéos sans aucun score après le tri 4, et marque « non vérifié » les lignes seulement provisoires.

## Rapport et relance automatique (v23)
- `data/runs/<semaine>/_rapport.md` commence par : **passage complet oui/non**, vidéos traitées / en_cours restantes (dont à traiter par le PC), erreurs bloquantes (anti-bot, outil absent, ffmpeg/erreur d'images, conflit git, crash). Complet = aucune erreur bloquante et plus aucune vidéo `pc_needed` sans tri 3-4 terminé.
- Anti-bot YouTube : le lot s'arrête, le passage est « incomplet : anti-bot » et **une relance unique est programmée 2 h plus tard** (tâche « ShadowLedger PC relance », `lancer_pc.bat daily relance`), au plus une fois par soir (`logs\relance.json`) ; l'heure figure dans le rapport. Non testé sous Windows (PowerShell `Register-ScheduledTask`).

## Builds (étape 2) sur le PC
- Prérequis : `py -3 -m pip install python-pptx opencv-python-headless`.
- **Essai sur une vidéo BOT** (hors classement, publie `docs/essais/builds/<id>.json`) : `py -3 pipeline\pc.py builds --video <ID_VIDEO> --mode bot` (ajouter `--no-git` pour ne rien pousser). La vidéo est téléchargée en 1080p, 1 image / 2 s sont lues jusqu'à 10 min, les images de l'écran de composition (bouton jaune d'entrée + onglet actif) sont gardées. Seul BOT a des zones calibrées ; POC, HOTM et GB ne téléchargent rien (`pas_de_build`).
- Semaine entière (top 10) : `py -3 pipeline\pc.py builds --semaine AAAA-MM-JJ` (calcule les builds, écrit les PowerPoint dans `exports/`, pousse `data/builds`). Non branché dans les tâches planifiées.
