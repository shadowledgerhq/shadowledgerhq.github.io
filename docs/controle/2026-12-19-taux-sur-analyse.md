# Taux de « sûres » semaine 17/12 (analyse du 19/12, données `data/runs/2026-12-17`, diag_sur.py)
Bilan : 2/17 sûres (GB 2/9, BOT 0/8, POC 0). Barre « sûr » inchangée.

## BOT 0/8 (causes lues dans les notes, vérifié)
| Cause | Vidéos | Réparable ? |
|---|---|---|
| Écran Results lu mais bandeau chrono non lu (« écran BOT illisible » : XA92VSDkb7w, 9HA0Wl0BOmY) | 2 | Non par assouplissement : test_tri34 impose « bandeau non lu = jamais sûr ». Piste : zone du bandeau à caler sur images réelles (PC). |
| Temps de jeu non lu, client ja (E3zOkiBGZxs, xjj7qO82Gcc, LOST AJ 9UwDG-D2oeI) | 3 | Zone `temps_jeu` masquée par le décor : à recaler sur images archivées |
| Temps instable / 1 seule image (YSRX0x-tGa0, 4-wVIHALUc0 : 14 ≠ 13) | 2 | Plus d'images à lire |
| Titre seul, Results jamais lu (AWE 1e3urXz4SyE) | 1 | Relecture vidéo (PC) |
| Semaine du titre « incohérente » (S21-1 sur E3zOkiBGZxs, xjj7qO82Gcc) | 2 | **Corrigé** : calendrier BOT faux (saison_ref S20 = 22/10 démentie : S21-1 = 17/12). Gain direct 0 (autre cause présente), mais retire un faux blocage et rejette à raison S20/S22 (LIT, X SLA). |
« Boss non contrôlé » : note commune à toutes les lignes, ne bloque pas.

## GB 2/9 (7 à vérifier)
Final Score illisible/1 image : Nomidor (rotation erreur), Yuta, RaidenShadow (RC 158 vs 155, conflit HR1) ; Results jamais lu (labels inconnus « en »/« arc » : Phoenix, DVSS) ; ZORO format 1280x652 ; Eden : Successor Score illisible. Éléments GB : aucune ligne bloquée par l'élément (notes sans cause d'élément).
Non corrigé ici : demande relecture sur images (docs/essais/ocr, basse résolution pour ZORO).

## 18 vidéos sans ligne : surtout des vidéos hors sujet (actualités, codes) tri 4 ; à écarter plutôt qu'à lire.
