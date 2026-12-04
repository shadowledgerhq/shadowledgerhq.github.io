# SUIVI — 3 Theorycraft & vidéos — 2026-12-03 (après-midi)
## Fait
- SPEC_ROTATION v2.2 vérifiée par Code (a-923 : 24 → 8 événements ; masque du portrait au centre)
- Gabarit vidéo v1 (`videos/GABARIT.md`) ; `video.json` = source unique ; `script.md` généré ; prototype de rendu (`videos/_prototype/`)
- Essai BOT 2026-11-12 (Baruka S20-4) : 81 s, FR + EN, sans voix, intro 2 s et outro 5 s (charte Réseaux, logo B), estimations signalées
- Constats : changements de chasseur à 12,8 / 15,4 / 18,3 s (홀맨, 크리스) ; écart en phase 2 (0,309 s) ; ouverture SJW avant 2,5 s (3/3)
- Clip vertical 1080 × 1920, 61-180 s (RESEAUX.md §4.1) : BOT = intro, classement, phases, timeline, points, build, outro (67 s)
- Gabarit vidéo v2 : POC (palier → Goal Progress → Rank Score) et GB, types `tableau`/`barres` codés par Code et vérifiés (exemples fictifs `videos/_exemples/`) ; HOTM retiré
## En cours
- Gabarit v4 codé et corrigé par Code (dézoom ×0,94, 03/12) ; clip vertical BOT 2026-11-26 rendu en mp4 FR et EN (68 s, sans voix ; fichiers hors dépôt, dans les fichiers du projet). Scripts passés à `anti-ai-writing`
- Vidéo BOT 2026-11-26 = reprise des données du 12/11 (décision d'Alexis du 28/11 : pas de BOT cette semaine) : `videos/2026-11-26/bot/` (video.json + script.md), titre adapté ; scène `team` absente tant que les chasseurs sont `inconnu` (rotations 12/11) et que slagate n'est pas consulté
- Builds du top 3 BOT 12/11 attendus après relance PC (SPEC_ETAPE2 v8) ; YSJFLd_OXww reste 19.517 à vérifier (semaine d'essai, pas de relecture par défaut)
## À faire
- **Nouveau départ (Alexis, 03/12)** : theorycraft BOT, POC, GB sur les runs de la semaine 2026-12-03 dès le passage PC du soir ; anciennes semaines = archives (règles, conversion RC du 26/11)
- Équipe théorique + gain estimé dès que chasseurs identifiés (discussion 9) et builds du top 3 relus (discussion 2)
- Vidéo BOT S21-1 quand Classements signale des runs S21 (contrôle du 03/12)
- Voix FR/EN quand l'échantillon d'Alexis sera fourni (CONTEXTE §9)
- 1res vidéos POC et GB sur données réelles après le gel du 03/12
- Critères « vidéo sûre » : `videos/GABARIT.md` §6 (03/12) ; clip BOT 26/11 : FR et EN contrôlés à 2 i/s (zone sûre OK), non publiable (1-5, 7, 9 non remplis)
- Partie theorycraft (gabarit §7, 03/12) : BOT 26/11 = équipe Ténèbres (Son Kihoon déduit, Sian Halat lu, soutien Isla/Lee Bora déduit → Thalia théorique), buffs ≥ 20 s > combat 19,5 s ; dossier `videos/2026-11-26/bot/theorycraft.md` ; 5 défauts de rendu → Code (§8, 03/12)
- mp4 BOT 26/11 avec theorycraft rendus (fichiers du projet) ; reste : `team` vertical sous le mot-clé → Code. SPEC_OPTIM v2 (`videos/_optim/`, inventaire de tous les leviers de la base) envoyée à Code le 03/12
- Optim v2 lue (03/12) : modèle non fidèle (12,7 s), seuls des Δ relatifs tiennent ; équipe Thalia : −0,33 s médian, non démontré
- Theorycraft chiffré (03/12) : theorycraft.md §8 rotation à la seconde (M/S/E), §9 chaque changement chiffré ; scènes `tc_rotation` et `tc_changements` (5 lignes max avec note) ; mp4 horizontal 191 s rendus. Attendu : Lee Bora au simulateur (Code §8), valeur Beste (BDD §9)
- GB Dargo semaine 03/12 (Feu + Ténèbres) : `videos/2026-12-03/gb/theorycraft.md` ; règle GB (ni QTE ni soutien des chasseurs) → Thalia garde plus que Lee Bora ; conversion ≈ +5,8 % dégâts = +1 RC (13 points 26/11 + 03/12, revue 04/12) ; classement 03/12 : Ténèbres > Feu de 3 RC chez Willian, écart de compte ×2,6 entre 205 et 188 ; Jerim Yung absent de la base (→ BDD)
- POC paliers : `videos/2026-12-03/poc/theorycraft.md` (faiblesse partout, PV partagés) ; données = titres seuls ; slagate POC d'avant refonte
- SPEC_OPTIM §8 (POC/GB, dégâts en temps fixe) → Code, à coder après relevés PC ; BOT §9 : Lee Bora −0,89 s non robuste
## Besoin d'Alexis
- Avis sur la vidéo d'essai (rythme, lisibilité)
## Demandes de modif du skill
- rien
