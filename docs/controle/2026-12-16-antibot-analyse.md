# Anti-bot TVCe9v_Goko — analyse de cause racine (16/12/2026)
[V] = vérifié dans le dépôt (commits `données: renfort …`, `processed.json`, config) ; [H] = supposé.

## Constats
- [V] TVCe9v_Goko n'est pas bloquée en soi : pc-boulot l'a téléchargée et lue le 12/12 16:17 (commit « lecture vidéo »). Elle est la 1re vidéo de la file quand la limite tombe, d'où ses échecs répétés.
- [V] Les 4 vidéos signalées (TVCe9v_Goko, ygdeluGj8dc, 67kcsl2I3A8, IeWBY4NrppY) sont dans `relectures_manuelles` v17, posée le 15/12 ~19:04 : relecture de vidéos déjà lues, donc nouveau téléchargement (le cache vidéo est local à chaque PC et n'est pas forcément sur le PC qui prend la relecture).
- [V] Blocs « not a bot » : lycée 15/12 19:52 (après 5 lectures), boulot 15/12 22:06 (après 5), boulot 16/12 08:00 (après 6). Aucun bloc avant, malgré 11 lectures d'affilée le 11/12 20:00 et 5 le 13/12 : la tolérance a baissé après le 1er bloc.
- [V] Après chaque pause réseau (90 min fixes), le PC repartait à plein régime (jusqu'à 25 vidéos) et retapait la limite.
- [H] Cookies Firefox du même compte sur 3 PC/adresses : facteur aggravant, non vérifiable depuis le cloud (journaux PC absents du dépôt).

## Correctif (source) — pipeline/pc_reseau.py, pc.py
- Mémoire des anti-bot dans `verrou/youtube` (`ab_n`, `ab_t`), conservée à chaque écriture du jeton.
- Régime prudent 24 h après un anti-bot : 2 vidéos max par passage et 240 s entre appels YouTube (`pc_local.json` : `prudent_h`, `prudent_max_videos`, `prudent_espacement_s`).
- Pause réseau doublée à chaque nouvel anti-bot dans ces 24 h : 90, 180, 360, 720 min (`antibot_reseau_max_min`).
- Barre « sûr » inchangée. Test : `test_antibot_regime_prudent_et_pause_doublee`.

## Limites
- [H] Effet réel non testé sur YouTube (cloud sans accès) : à vérifier aux passages du 16/12 (alerte « régime prudent » dans le rapport).
- Non couvert : builds (composition.py) hors jeton ; relectures sur un PC sans cache.
- Nouveau régime : un lot de relectures prend plus de passages (2 vidéos × 2 PC par 2 h).
