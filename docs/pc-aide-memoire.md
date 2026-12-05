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

Les PC prennent les horaires seuls au passage suivant. Si le pc perso est muet depuis 3 h, les renforts prennent le relais.

## 2. Où lancer les commandes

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

1. **Le pull est bloqué par des fichiers locaux modifiés** : `git stash`, puis relancer `0_demarrer.bat`. (`0_demarrer.bat` fait déjà `git checkout -- data` avant le pull.)
2. **Identité git manquante** (« Please tell me who you are », PC lycée) : corrigé dans `pc.py` (la commande `pc.py identite` pose l'identité si absente ; fusionné dans main). Le PC la prend au pull suivant ; `8_verifier_taches.bat` la contrôle aussi.
3. **PC muet** : lancer `0_demarrer.bat`, puis `4_journal.bat` et `8_verifier_taches.bat`. Vérifier aussi qu'il n'est pas en veille ni éteint.

## 4. Lire `docs/etat_pc.md`

Page automatique (ne pas modifier), mise à jour 2 fois par jour et à chaque note de PC. En tête : une ligne **À corriger** si un PC est muet. Puis, par PC :
- **Dernière activité** : le PC est vivant si < 2-3 h. **Muet** = en veille, éteint ou tâche cassée.
- **Dernier passage terminé / vidéos lues / poussé sur GitHub** : « poussé : non » = rien n'est arrivé.
- **Erreurs du dernier passage** : « aucune » attendu.
- **Verrous** : vidéos en cours de lecture ; un verrou bloqué (PC éteint en route) se libère seul après 90 min.
- **Jeton YouTube** : libre ou pris (un seul PC télécharge à la fois ; voir anti-bot).
