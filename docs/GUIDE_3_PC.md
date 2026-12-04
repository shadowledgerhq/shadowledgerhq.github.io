# Les 3 PC de Shadow Ledger (plan + guide pas à pas)

## En deux mots
- **pc perso** = le chef. Il fait tout comme avant (classement, gel du jeudi, builds, rotation) et lit les vidéos dans l'ordre normal.
- **pc lycée** et **pc boulot** = les renforts. Ils ne font qu'une chose : lire des vidéos (OCR des images) et envoyer le résultat sur GitHub. Ils prennent la liste **par la fin**, le pc perso par le début : ils ne lisent donc jamais la même vidéo.
- **Secours** : si le pc perso n'a pas donné signe de vie depuis 3 h (en veille, éteint), les renforts prennent la liste dans l'ordre normal, candidates du top 10 d'abord. Le pc perso reprend la main dès qu'il se réveille.
- Chaque lecture est envoyée sur GitHub **tout de suite après la vidéo** (avant, c'était seulement à la fin du passage : un PC qui s'endormait perdait tout).

## Comment deux PC ne lisent pas la même vidéo
Avant de lire une vidéo, un PC pose un « verrou » sur GitHub : une petite branche nommée `verrou/<id de la vidéo>`. GitHub n'en accepte qu'une : le premier PC gagne, l'autre passe à la vidéo suivante. Ces branches ne touchent pas aux données. Un verrou dure 90 min (PC éteint en route : un autre PC reprend). Une fois la vidéo lue, le verrou reste 6 h en « fait » pour que personne ne la relise avant que les données soient arrivées. Les PC se signalent aussi toutes les fois qu'ils passent (« battement » = `verrou/pc-<nom>`).
Ce qui reste **réservé au pc perso** : classement, gel, relectures, builds, PowerPoint, rotation de rattrapage, passage hebdomadaire.

## Ce qui change dans le code
- `pipeline/pc_reseau.py` (nouveau) : verrous, battement, rôles, secours. Tests : `pipeline/tests/test_pc_reseau.py`, `test_pc_reseau_passage.py`.
- `pipeline/pc.py` : un PC avec un nom (`pc_nom`) verrouille chaque vidéo, pousse après chacune, et un renfort saute classement/gel/rapport commun (il écrit seulement `data/pcs/<nom>.json`). `pc.py reseau` teste la liaison. Sans `pc_nom`, **rien ne change** (comportement d'avant).
- `pipeline/pc/installer_reseau.ps1`, `outils-pc/10_installer_ce_pc.bat`, `11_test_reseau.bat` (nouveaux).

## Guide d'installation (à faire une fois par PC)

### Sur le pc perso (5 minutes)
1. Double-clique `outils-pc\1_mettre_a_jour.bat` (récupère le nouveau code).
2. Double-clique `outils-pc\10_installer_ce_pc.bat`, tape **1**, Entrée.
3. À la fin, tu dois lire « Battement envoyé à GitHub : OUI ». Sinon, copie le texte à Claude.
Les tâches existantes (19h30, 21h30, 23h30, jeudi 01h15) ne changent pas.

### Sur le pc lycée puis le pc boulot (30 à 45 minutes la première fois)
*(Vérifie d'abord que tu as le droit d'installer des logiciels sur ce PC.)*
1. Dans une invite de commandes, installe les programmes (un par un) :
   `winget install Python.Python.3.12`, `winget install Git.Git`, `winget install Gyan.FFmpeg`, `winget install UB-Mannheim.TesseractOCR` (coche **Korean** et **Japanese** dans « Additional language data »), `winget install DenoLand.Deno`. Ferme puis rouvre l'invite.
   Les modules Python (dont `tzdata`) sont installés automatiquement par l'étape 5. PATH de Tesseract : `docs/PC_ALEXIS.md`, étape 2.
2. Récupère le dépôt : `git clone https://github.com/shadowledgerhq/shadowledgerhq.github.io.git` (une fenêtre te demande de te connecter à GitHub : connecte-toi avec ton compte).
3. **Firefox** : ouvre YouTube et **connecte-toi** (même compte que sur le pc perso ou un compte secondaire). Laisse Firefox installé.
4. Dans le dossier du dépôt, double-clique `outils-pc\5_test_antibot.bat` (après l'étape 5 si les modules manquent ; il trouve les réglages YouTube qui marchent sur ce PC et les enregistre).
5. Double-clique `outils-pc\10_installer_ce_pc.bat` et tape **2** (lycée) ou **3** (boulot), Entrée. Il crée une tâche « ShadowLedger PC renfort » : un passage toutes les 2 h dans la journée (lycée dès 08h10, boulot dès 08h40, PC allumé et session ouverte).
6. Lis « Battement envoyé à GitHub : OUI ». Puis `outils-pc\2_passage_une_video.bat` pour un premier essai.

### Vérifier que tout marche
- `outils-pc\11_test_reseau.bat` (sur n'importe quel PC) : liste les PC vus par GitHub et depuis combien de minutes.
- `outils-pc\4_journal.bat` : les dernières lignes du journal. Cherche « Réseau de PC » (qui est vivant) et « verrouillée par un autre PC, ignorée » (preuve que deux PC ne se marchent pas dessus).

## Si ça ne marche pas
- « Battement… NON » : le PC n'est pas connecté à GitHub (identifiants) ou le réseau (lycée, boulot) bloque GitHub. Copie le texte à Claude.
- « anti-bot YouTube » : Firefox pas connecté à YouTube sur ce PC, relance `5_test_antibot.bat`.
- Un PC éteint en pleine lecture : rien de perdu, sa vidéo est reprise par un autre PC après 90 min.
- Retirer un renfort : PowerShell, `Unregister-ScheduledTask -TaskName 'ShadowLedger PC renfort' -Confirm:$false`.

## À vérifier (hypothèses prudentes)
- Le pc perso est le plus puissant [à vérifier] ; sinon change `pc_role` dans `pipeline\config\pc_local.json` (`principal` / `renfort`) : un seul PC doit être `principal`.
- GitHub accepte de créer des branches `verrou/*` avec les identifiants de ces PC : confirmé par `11_test_reseau.bat` au premier essai.
- Le rendu des clips vidéo ne figure pas dans ce dépôt (aucun script de rendu trouvé dans `pipeline/`) : rien à répartir de ce côté pour l'instant [à vérifier].
