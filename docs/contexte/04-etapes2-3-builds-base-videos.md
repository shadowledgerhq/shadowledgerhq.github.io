# Contexte SLA — 04 Étapes 2, 3a, 3b : builds, base de données, theorycraft et vidéos (§4)

### Étape 2 — Builds du top 10 (automatisée en grande partie)

- Mêmes tris que l'étape 1, sur le **top 10 de chaque mode**. Une vidéo ne s'arrête pas quand une partie du stuff est trouvée : elle passe au tri suivant avec ce qui est déjà trouvé.
- Éléments recherchés : persos, armes, 3 ombres (si le mode le permet), successeur (si le mode le permet), artefacts de chaque perso, skills et bénédictions (si Sung Jin Woo), noyaux, **stats principales** des persos.
- Statut final : `build_complet`, `build_partiel` ou `pas_de_build`.
- POC/GB : une vidéo avec 2 runs = 2 builds distincts ; le build reprend le champ `element` de la run.
- Reconnaissance des objets : comparaison d'images (OpenCV) avec la **banque d'icônes** et les cartes de chasseurs (discussion 9).
- Source unique : un JSON par build. Un **PowerPoint par vidéo du top 10** est généré automatiquement (1 slide par élément du build) ; il sert de base pour les vidéos. Détail : `docs/SPEC_ETAPE2.md`.

### Étape 3a — Base de données du jeu

- Fichiers JSON découpés par catégorie : chasseurs, armes, sets d'artefacts, noyaux, bénédictions, ombres, successeurs, compétences de Sung Jin Woo, etc.
- Chaque entrée : identifiant, nom **FR + EN** (+ coréen si possible), rareté, effets, passifs, conditions d'activation, valeurs par niveau, source, date de vérification, version du jeu.
- Banque d'icônes : une image par objet, construite à partir de captures et de slagate (autorisé).
- Mise à jour à chaque patch, à partir des notes des développeurs sur le forum officiel Netmarble.
- La base sera aussi affichée sur le site (fiches).

### Étape 3b — Theorycraft et vidéos

- **3 vidéos par semaine**, une par mode suivi, version **compte au maximum** uniquement (pas de F2P). Un guide POC ou GB peut servir plusieurs semaines tant que le boss ne change pas ; la vidéo BOT est refaite chaque semaine et publiée en début de semaine.
- Alexis ne joue pas : vidéos **100 % schémas** (composition, stuff, rotation sur une timeline, timings, estimation des dégâts). Aucun extrait de gameplay de tiers.
- Base de départ : les meilleures runs réelles du classement, améliorées ou remplacées par une équipe nouvelle.
- **Rotation** : vient du relevé automatique `data/rotations/` (`docs/SPEC_ROTATION.md` : compétences détectées par le passage en recharge des boutons du HUD ; top 3, BOT d'abord ; passage PC, la vidéo étant déjà téléchargée). Aucun relevé manuel.
- Tout ce qui n'est pas observé dans une run réelle est présenté comme une **estimation calculée**, sources citées. Objectif : « le guide le plus optimisé connu à date ».
- Chaque choix est justifié (pourquoi ce perso, ce set, cette rotation, ce timing).
- Voix : **clone de la voix d'Alexis** (outil gratuit à licence commerciale, ex. Chatterbox ou OpenVoice ; licence à vérifier). Échantillon de voix fourni par Alexis.
- Script rédigé en FR et en EN.
- Avant le lancement : vidéos produites en interne seulement (section 2).
