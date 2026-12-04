# Shadow Ledger — formats JSON (§3 du skill)

## 3. Formats JSON

### Run (data/runs/<semaine>/<classement>.json, liste)

Fichiers : `poc.json`, `gb.json`, `bot.json`.

```json
{
  "run_id": "poc-2026-11-12-dQw4w9WgXcQ",
  "week": "2026-11-12",
  "mode": "poc",
  "channel_id": "UCxxxxxxxxxxxxxxxxxxxxxx",
  "player": "nom de la chaîne",
  "channel": "nom de la chaîne",
  "video_id": "dQw4w9WgXcQ",
  "video_ids": ["dQw4w9WgXcQ"],
  "published_at": "2026-11-13T18:02:00+01:00",
  "lang": "ko",
  "score": {"total": 4268000000, "runs": [2134000000, 2134000000], "unit": "damage"},
  "score_source": "titre | description | sous-titres | miniature | debut-fin | video-complete",
  "exact": true,
  "confidence": "sur | a_verifier",
  "rank": 1,
  "notes": ""
}
```

Unités : `rank_score` (POC depuis le 19/11/2026 ; `damage` avant), `seconds` (BOT), `rage_count` (GB).

- `channel_id` = clé du joueur. `video_id` = vidéo de la meilleure run ; `video_ids` = toutes les vidéos utilisées (les 2 runs POC/GB peuvent venir de 2 vidéos).
- `rank` : seulement pour les lignes `confidence: sur` ; sinon `null`. POC et GB : une seule run `sur` suffit pour être classé (note `une seule run`) ; la 2e run, trouvée plus tard, complète le total.
- Notes normalisées (champ `notes`) : `une seule run`, `compteur animé` (valeurs croissantes d'une animation, seule la finale compte).
- Seul l'écran RESULT donne un score sûr, **sans exception** (GB : le `Personal Record` identifie le groupe, il ne classe jamais une run non filmée). Détail : `docs/SPEC_ETAPE1.md` du dépôt (v30 au 17/11/2026).

Champs supplémentaires :
- `"bot_season_week"` (BOT uniquement) : semaine de saison lue dans le titre (`"S20-4"`) ou `null`.
- `"player_ingame"` (BOT uniquement) : pseudo en jeu lu dans le bandeau du bas, à titre d'information.
- `"runs_detail"` : liste d'un objet par run, dans le même ordre que `score.runs`. Champs communs :
  `{"video_id": "", "published_at": "", "t": 0, "stage": "", "team": null, "score_source": "", "exact": true}`
  (`t` = secondes dans la vidéo ; `stage` = libellé du boss ou du stage lu à l'écran ; `team` = POC : équipe 1, 2 ou `null` ; GB : groupe 1, 2 ou `null`).
  - POC et GB, en plus : `{"element": "light | fire | water | wind | dark | null", "element_source": ""}` — lu sur les chasseurs à l'écran, sinon dans le titre ; distingue les équipes/groupes quand `team` est inconnu. Deux runs d'une même ligne n'ont jamais de chasseur commun (sinon `a_verifier`). L'Excel affiche l'élément au lieu de « Groupe/Équipe 1/2 ».
  - POC, en plus : `{"sjw": 0, "successor": 0, "hunters": [0, 0, 0]}` ; contrôle : somme = score de la run.
  - GB, en plus : `{"damage": 0, "damage_exact": true, "damage_source": "results | record | hud"}` (`damage` = `Final Score` ; `damage_exact` = `false` si arrondi — `Personal Record` 17.28T, titre ou HUD — et `null` si aucun dégât lu ; `damage_source: record` = `Total Score` du Personal Record quand un seul groupe a joué ; `team` = groupe, connu aussi par `No history`) ; contrôle Results : `Player's Score` + 6 `Hunter Rank` = `Final Score` ; contrôle Personal Record : `Total Rage Count` = RC groupe 1 + RC groupe 2.
- Score POC = « 이번 기록 » de l'écran RESULT, jamais « 기존 기록 » ni l'écran de composition. Jamais le score de l'écran de composition, quel que soit le mode.

### Autres fichiers de l'étape 1 (détail : SPEC_ETAPE1.md §5)

| Fichier | Contenu |
| --- | --- |
| `data/runs/<semaine>/_lectures.json` | Toutes les lectures de score des tris, chacune avec `regles` (version des règles du tri 1 ; une lecture plus ancienne est refaite) ; entrée de `classement.py` |
| `data/runs/<semaine>/_videos.json` | Par vidéo : titre, chaîne, miniature, durée, `mode_guess` |
| `data/runs/<semaine>/_meta.json` | `{week, start_utc, end_utc, frozen, frozen_at}` |
| `data/runs/<semaine>/_boss.json` | Boss / stage de référence déduit (mode, gate, libellé, nombre de vidéos) |
| `data/runs/<semaine>/_rapport.md` | Rapport du dernier passage (quota, vidéos, `a_verifier`, alertes, erreurs) |
| `data/processed.json` | Par video_id : état du traitement ; `pc.sous_titres` et `pc.rotation` = `fait` \| `absent` \| `erreur` |
| `data/channels.json` | `{channel_id, name, uploads_playlist, added_at, source: manuel \| auto}` |

### Build (data/builds/<semaine>/<mode>/<run_id>-<n>.json)

Format complet : `docs/SPEC_ETAPE2.md` §1.2 du dépôt (fait foi ; version courante en tête du fichier). Points clés :
- un build = une run (`runs_detail[i]` → `<run_id>-<i+1>.json`) ;
- `status` : `build_complet | build_partiel | pas_de_build` ; `confidence` : `sur | a_verifier` ;
- identifiants = `id` de la base ; élément non reconnu = `null` ou `unmatched`, jamais inventé ni complété à la main ;
- POC et GB : `element` repris de la run ;
- `sjw.skills` : 6 emplacements `skill_1`, `skill_2`, `ultimate`, `qte_1`, `qte_2`, `qte_3` (`level` peut rester `null`) ;
- stats facultatives (jamais comptées dans le statut).

### Rotation (data/rotations/<semaine>/<mode>/<video_id>.json)

Relevé automatique de l'ordre des compétences (passage en recharge des boutons du HUD), fait sur le PC après les tris 3-4 ; top 3, BOT d'abord. Aucun relevé manuel.

Format complet : `docs/SPEC_ROTATION.md` §3 du dépôt (fait foi ; version courante en tête du fichier). Points clés : un objet par run dans `runs[]` (`run_start_t`, `run_end_t`, `duration_s`, `events`, `limites`) ; chaque événement a `t` (vidéo) et `t_run` (depuis le début de la run), `hunter` (`sjw`, id de la base ou `inconnu`), `slot`, `source`, `confidence` (`sur` | `a_verifier`). Rapport : `data/rotations/<semaine>/_rapport.md`.

### Objet de la base (data/db/<categorie>.json, liste)

```json
{
  "id": "identifiant-stable",
  "name": {"fr": "", "en": "", "ko": ""},
  "rarity": "",
  "effects": [],
  "conditions": [],
  "values_by_level": {},
  "icon": "data/icons/<categorie>/<id>.png",
  "source": "url",
  "verified_at": "AAAA-MM-JJ",
  "game_version": ""
}
```

Un champ inconnu reste vide : ne jamais inventer une valeur de jeu.

Champs propres à chaque catégorie : voir `data/db/_schema.md` dans le dépôt, qui complète ce format commun.

