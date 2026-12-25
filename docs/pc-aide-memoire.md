# Aide-mémoire des 3 PC (interne)

Heures de Paris. Détail : `docs/contexte/06-calendrier.md` (horaires), `docs/GUIDE_3_PC.md` (plan). Mis à jour le 05/12/2026.

## 1. Rythme réel

| Qui | Quand | Rôle |
| --- | --- | --- |
| pc perso (principal) | 08h, 16h, 00h (mercredi : 22h au lieu de 00h) + jeudi 01h (passage final) | classement, builds, rotation, gel du jeudi |
| pc boulot (renfort) | toutes les 2 h, 08h à 22h | lecture des vidéos (OCR) seulement |
| pc lycée (renfort) | toutes les 2 h, 09h à 23h | idem |
| GitHub | midi 12h, daily 18h, veille 11h45 et 23h45, final jeudi 01h | passages dans le cloud |
| Claude | contrôle 08h30 chaque jour (audit complet le jeudi) | rapport `docs/controle/AAAA-MM-JJ.md` |

Les PC prennent les horaires seuls au passage suivant. Répartition de la lecture (05/12) : le boulot prend la file par le début (candidates au top 10), le lycée par la fin ; le perso ne lit qu'en secours (aucun renfort vu depuis 3 h). Si le boulot est muet depuis 3 h, le lycée reprend aussi par le début.

## 2. Où lancer les commandes

**Rien sur le Bureau** (25/12) : aucun raccourci ni fichier du projet ; ceux qui existent sont retirés au passage suivant. Pour lancer à la main sans raccourci : Win+R, puis le chemin complet du `.bat`, par exemple sur le pc lycée :

```
C:\Users\Eleve\shadowledgerhq.github.io\outils-pc\0_reparer_et_lancer.bat
```

Dossier du dépôt (le même nom de dossier sur les 3 PC) :
- **perso** : `%USERPROFILE%\Documents\shadowledgerhq.github.io`
- **lycée** : `%USERPROFILE%\shadowledgerhq.github.io` (pas dans Documents)
- **boulot** : `%USERPROFILE%\shadowledgerhq.github.io` (même forme que le lycée ; à vérifier sur place)

Toujours **deux lignes séparées**, dans cet ordre (sinon « fichier introuvable » : mauvais dossier) :

```
cd outils-pc
0_demarrer.bat
```

(On peut aussi double-cliquer le `.bat` dans l'Explorateur, dossier `outils-pc`.)

| Fichier | Ce qu'il fait |
| --- | --- |
| `0_demarrer.bat` | Point d'entrée unique, relançable sans risque : pull, modules, ffmpeg/Tesseract, nom du PC, tâches planifiées, test GitHub. À lancer en cas de doute. |
| `3_passage_complet.bat` | Passage quotidien complet à la main. Éviter pendant un passage planifié (le 2e est refusé). |
| `4_journal.bat` | 40 dernières lignes de `logs\pc.log` : à coller à Claude en cas de problème. |
| `8_verifier_taches.bat` | Prochains passages des tâches planifiées de ce PC + identité git. |

Autres : `6_horaires_ce_pc.bat` (réapplique les horaires), `5_test_antibot.bat` (anti-bot YouTube), `11_test_reseau.bat` (quels PC GitHub voit).

## 3. Pannes du 05/12

1. **Le pull est bloqué par des fichiers locaux modifiés** : plus rien à faire à la main. `0_demarrer.bat`, `lancer_pc.bat` et `1_mettre_a_jour.bat` mettent les fichiers locaux de côté (`git stash`), font le pull, puis les remettent ; si la remise est impossible, ils restent dans `git stash` (rien n'est jeté). Double-clic suffit : le script se place seul dans le bon dossier et l'affiche (« Dossier du depot utilise »).
2. **Identité git manquante** (« Please tell me who you are », PC lycée) : corrigé dans `pc.py` (la commande `pc.py identite` pose l'identité si absente ; fusionné dans main). Le PC la prend au pull suivant ; `8_verifier_taches.bat` la contrôle aussi.
3. **PC muet** : lancer `0_demarrer.bat`, puis `4_journal.bat` et `8_verifier_taches.bat`. Vérifier aussi qu'il n'est pas en veille ni éteint.

## 4. Lire `docs/etat_pc.md`

Page automatique (ne pas modifier), mise à jour 2 fois par jour et à chaque note de PC. En tête : une ligne **À corriger** si un PC est muet. Puis, par PC :
- **Dernière activité** (heure de Paris) : un battement part au début de chaque passage ; il est normal que le perso se taise 8 h entre deux passages. **Muet** = un passage attendu (voir « Prochain passage attendu ») n'a donné aucun signe : en veille, éteint ou tâche cassée. La page donne alors l'heure du dernier signe et la commande à lancer sur ce PC. Un renfort n'est signalé qu'après 2 passages manqués.
- **Vidéos** : « file vue au départ » (à lire) → « lues » (téléchargées et lues) ; « écartées sans téléchargement », « prises par un autre PC », « laissées (PC en secours) » ; si rien n'est lu, la raison est écrite (file vide, YouTube en pause, vidéos prises, etc.).
- **Dernier passage terminé / vidéos lues / poussé sur GitHub** : « poussé : non » = rien n'est arrivé.
- **Erreurs du dernier passage** : « aucune » attendu.
- **Verrous** : vidéos en cours de lecture ; un verrou bloqué (PC éteint en route) se libère seul après 90 min.
- **Jeton YouTube** : libre ou pris (un seul PC télécharge à la fois ; voir anti-bot).

## PC resté muet (09/12)

Double-clic sur `outils-pc\12_diagnostic_arret.bat` : rassemble les arrêts/redémarrages Windows, les tâches planifiées et la fin de `logs\pc.log`, puis l'envoie au dépôt (`docs/essais/diagnostic/`). Rien à copier. Les notes `data/pcs/pc-*.json` portent aussi `uptime_h` (heures depuis le démarrage de Windows : une valeur petite après un silence = redémarrage, souvent une mise à jour).
