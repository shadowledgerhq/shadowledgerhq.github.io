# Les 3 PC de Shadow Ledger (plan + guide pas à pas)

## En deux mots
- **pc perso** = le chef. Il fait tout comme avant (classement, gel du jeudi, builds, rotation) et lit les vidéos dans l'ordre normal.
- **pc lycée** et **pc boulot** = les renforts. Ils ne font qu'une chose : lire des vidéos (OCR des images) et envoyer le résultat sur GitHub. Ils prennent la liste **par la fin**, le pc perso par le début : ils ne lisent donc jamais la même vidéo.
- **Depuis le 06/12 : répartition par poids** (`repartition` dans `pipeline/config/pc_horaires.json`, commun aux 3 PC) : boulot 55 %, perso 30 %, lycée 15 %. Chaque vidéo a un PC propriétaire (tiré de son identifiant). Un PC lit sa part, puis celle d'un PC absent (pas vu depuis 1 h et pas de passage prévu dans les 90 min). Le réglage « secours » du perso n'a plus d'effet. Rien à changer sur les PC : `git pull` suffit.
- **Secours** : si le pc perso n'a pas donné signe de vie depuis 3 h (en veille, éteint), les renforts prennent la liste dans l'ordre normal, candidates du top 10 d'abord. Le pc perso reprend la main dès qu'il se réveille.
- Chaque lecture est envoyée sur GitHub **tout de suite après la vidéo** (avant, c'était seulement à la fin du passage : un PC qui s'endormait perdait tout).

## Comment deux PC ne lisent pas la même vidéo
Avant de lire une vidéo, un PC pose un « verrou » sur GitHub : une petite branche nommée `verrou/<id de la vidéo>`. GitHub n'en accepte qu'une : le premier PC gagne, l'autre passe à la vidéo suivante. Ces branches ne touchent pas aux données. Un verrou dure 90 min (PC éteint en route : un autre PC reprend). Une fois la vidéo lue, le verrou reste 6 h en « fait » pour que personne ne la relise avant que les données soient arrivées. Les PC se signalent aussi toutes les fois qu'ils passent (« battement » = `verrou/pc-<nom>`).
Ce qui reste **réservé au pc perso** : classement, gel, relectures, builds, PowerPoint, rotation de rattrapage, passage hebdomadaire.

## Ce qui change dans le code
- `pipeline/pc_reseau.py` (nouveau) : verrous, battement, rôles, secours. Tests : `pipeline/tests/test_pc_reseau.py`, `test_pc_reseau_passage.py`.
- `pipeline/pc.py` : un PC avec un nom (`pc_nom`) verrouille chaque vidéo, pousse après chacune, et un renfort saute classement/gel/rapport commun (il écrit seulement `data/pcs/<nom>.json`). `pc.py reseau` teste la liaison. Sans `pc_nom`, **rien ne change** (comportement d'avant).
- `outils-pc/0_demarrer.bat` (point d'entrée unique), `pipeline/pc/installer_reseau.ps1`, `11_test_reseau.bat`, `requirements-pc.txt` (nouveaux).

## Guide d'installation : un seul fichier, `outils-pc\0_demarrer.bat`
Le même fichier sur les 3 PC. Double-clique dessus : il fait tout et on peut le relancer sans risque (il ne redemande rien).
Ce qu'il fait : vérifie/installe Git et Python, met le code à jour (`git pull`), installe les modules Python, installe ffmpeg et Tesseract si absents (winget), demande **une seule fois** quel PC c'est (1 perso, 2 lycée, 3 boulot), crée la tâche planifiée si elle manque (renforts seulement ; **le pc perso garde ses tâches**), puis teste GitHub.

### Sur chaque PC
1. Récupère le dépôt une première fois : dans une invite de commandes, `git clone https://github.com/shadowledgerhq/shadowledgerhq.github.io.git` (connecte-toi à GitHub si on te le demande). *(Sur le lycée/boulot, vérifie que tu as le droit d'installer des logiciels.)*
2. Ouvre le dossier `shadowledgerhq.github.io\outils-pc` et double-clique `0_demarrer.bat`.
3. Si le fichier te dit « Ferme cette fenêtre et double-clique de nouveau » (Git ou Python vient d'être installé) : fais-le.
4. Premier lancement : tape **1**, **2** ou **3** puis Entrée.
5. Attends « Battement envoyé à GitHub : OUI ». Sinon copie le texte à Claude.
6. Lycée et boulot seulement : ouvre **Firefox**, connecte-toi à YouTube, puis double-clique `outils-pc\5_test_antibot.bat`.
Les passages planifiés font eux-mêmes un `git pull` avant de travailler (`lancer_pc.bat`) : plus rien à mettre à jour à la main.
Le coréen et le japonais de Tesseract sont téléchargés automatiquement (dossier utilisateur `%LOCALAPPDATA%\ShadowLedger\tessdata`, sans droits admin). Si « ATTENTION » s'affiche, copie le texte à Claude : les vidéos BOT et GB (anglais) marchent quand même.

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
