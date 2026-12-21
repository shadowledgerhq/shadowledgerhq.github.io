# Taux de « sûr », suite (semaine 17/12, 21/12 au soir)

Barre « sûr » inchangée. Fait suite à `taux-sur-2026-12-21.md`.

| Mode | Avant | Maintenant | Ce qui manque |
|---|---|---|---|
| GB | 9/13 | 9/13 (9/12 dès que Phoenix, autre mode, est retirée par le prochain passage PC) | voir plus bas |
| BOT | 1/16 | 1/16 | relecture par les PC (images jamais archivées, donc rien à relire hors ligne) |
| POC | 0/3 | 0/3 | idem |

## Causes et correctifs
- **BOT : l'écran RESULT était vu sur environ 12 vidéos, puis refusé.** tesseract ne lit pas le bandeau ou le temps de jeu. `chrono_gabarits.py` lit les chiffres par gabarits (16:9, téléphone, Short) et vote avec tesseract ; bandeau et dernière phase comparés.
- **Client coréen classé en Guild Boss** : reconnu comme BOT.
- **Shorts téléchargés en 608x1080** (61 vidéos) : `-S res:1080` prend maintenant du 1080x1920.
- **Écran jamais trouvé (BOT, POC)** : toute la vidéo est balayée après le tri 4 (`balayer_bot` 2 s, `balayer_palier` 3 s).
- **Phoenix 3nJb48u-fZE** : « Clash of Memories », autre mode, comptée GB par sa description. Rejet si le titre ne cite aucun mode classé (`rejet_titre.autres_modes`).
- **DVSS 2qFTXXUryJo** : client français ajouté (HUD vu ; libellés du Results supposés, à vérifier).
- **Relectures v19** : 19 vidéos en 3 vagues, la suivante s'ouvre quand il en reste au plus 2 à lire (anti-bot).

## Mesuré sur images réelles
- Gabarits BOT : 3 écrans, 5 formats simulés chacun, aucune valeur fausse ; Shorts 1080x1920 complets 2 fois sur 3, en 608x1080 partiels.
- Aucun faux positif sur 150 images GB.
- Non testé : téléchargement réel sur YouTube (bloqué dans le cloud), seulement le choix de format simulé.

## Restent non sûres par la règle, pas par la lecture
- **HS Retro OYteO8qlvO0** : RC 27 et dégâts lus, mais équipe aux éléments mélangés.
- **RaidenShadow BrD0Ha2r4Ao + P1LBhWkxlZc** : 158 et 144 lus, la somme de la 1re run est exacte (6 854 604 400 137, corrige le doute du rapport précédent). La courbe RC/dégâts attend 3 et 4,5 RC de moins. Elle paraît trop basse sous 1e13 (écarts positifs, de 0,5 à 5,9 RC, sur 5 autres vidéos des semaines passées), mais élargir ce contrôle est la décision d'Alexis : non fait.
