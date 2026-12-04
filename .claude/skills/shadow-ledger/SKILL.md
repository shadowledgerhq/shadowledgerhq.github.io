---
name: "shadow-ledger"
description: "Conventions du Projet SLA (Shadow Ledger, Solo Leveling: Arise) : glossaire, formats JSON (runs, builds, rotations, base), SUIVI.md, règles de discussion et checklists de contrôle."
---

# Shadow Ledger — conventions du Projet SLA

Le contexte (décisions, étapes, calendrier) : index `docs/CONTEXTE.md` du dépôt, qui renvoie à `docs/contexte/<section>.md` : ne lire que la section utile. Ce skill donne les règles de forme communes à toutes les discussions.

## 1. Glossaire

| Terme | Sens |
| --- | --- |
| POC | Power Of Calamity. Depuis la refonte du 19/11/2026 : paliers, Rank Score = 1 000 000 × (palier − 1 + progression), les 2 équipes partagent les PV du boss (le score cumule les deux) ; ordre (28/11/2026) : palier, puis Goal Progress, puis Rank Score, égalité sur les trois = ex aequo ; score d'une équipe = son Total Contribution (jamais un critère) ; plus d'élément imposé (SPEC_ETAPE1 §9). Avant : dégâts max, une run = une équipe, total = équipe 1 + équipe 2. |
| BOT | Battlefield Of Time. Chrono le plus court (secondes) = dernière phase de l'écran `Results`. **Un seul classement** par semaine (Challenge retiré du jeu en mai 2026). Saison = 4 semaines de jeu (1 boss/semaine) + 1 semaine de calcul sans classement ; semaine de saison notée `S<n>-<w>`. |
| GB | Guild Boss. Classement : Rage Count le plus élevé ; **seules les runs filmées (écran Results) comptent** ; une run = un groupe (6 chasseurs + SJW), total = meilleure run filmée de chaque groupe ; égalité départagée par la somme des dégâts. Le `Personal Record` sert seulement à identifier le groupe. |
| HOTM | Hall Of The Monarchs. **Arrêté définitivement le 28/11/2026** (décision d'Alexis) : plus de classement, builds, vidéo, page ni post ; vidéo HOTM → `rejected` (`mode_arrete`). Données de 2026-11-12 gardées en archive. |
| RC | Rage Count, unité de score du GB. |
| SJW | Sung Jin Woo. |
| Joueur | Une chaîne YouTube, identifiée par `channel_id`. |
| Reset | Jeudi 01h00, heure de Paris, pour les modes suivis (POC, BOT, GB). |
| Semaine | Identifiée par la date du jeudi où elle commence : AAAA-MM-JJ. |
| Tri 1 à 4 | 1 titre/description/sous-titres · 2 miniature · 3 début (10 s) et fin (30 s), 1 img/2 s · 4 vidéo entière, 1 img/10 s. |
| Top 10 | Les 10 premiers de chaque mode, seuls analysés à l'étape 2. |

## 2. Fichiers et dossiers

- Les documents du dépôt (`docs/`, `data/`, `suivi/`) ne ressortent pas dans la recherche du Projet SLA : dans une discussion claude.ai, les lire en clonant le dépôt public `https://github.com/shadowledgerhq/shadowledgerhq.github.io` (ou via la source GitHub synchronisée du projet).
- Arborescence : `docs/contexte/07-depot.md` (§6). Spécifications détaillées : `docs/SPEC_ETAPE1.md`, `docs/SPEC_ETAPE2.md`, `docs/SPEC_ROTATION.md` du dépôt (seules à faire foi ; plus de copie dans le Projet). Chaque spec = état actuel court ; l'historique des versions est dans `docs/archives/`, à ne lire qu'en cas de besoin.
- Toute spécification est poussée dans `docs/` du dépôt **avant** d'être envoyée à la discussion Code. Chaque discussion (1 à 9) pousse elle-même, **seulement dans sa zone** (CONTEXTE §7, « Droit de pousser »), sur une branche `claude/<discussion>-<sujet>` (fusion automatique dans `main`) ; accès par `add_repo` (push) ; hors de sa zone, message au propriétaire.
- Demande hors de ta zone : la signaler au chat central (plus de boîtes `BOITE.md`, archivées dans `docs/archives/`).
- Aucun relevé manuel : scores, builds, éléments autorisés et rotations sont relevés par le pipeline ; ne jamais écrire « à relever à la main ».
- Noms de fichiers en minuscules, sans accents ni espaces, mots séparés par `-`.
- Codes de mode dans les fichiers : `poc`, `bot`, `gb`.
- Dates au format AAAA-MM-JJ ; heures en heure de Paris, sauf dans les workflows (UTC).

## 3. Formats JSON → `references/formats-json.md`

À lire seulement pour écrire ou lire : run (`data/runs/`), autres fichiers de l'étape 1, build, rotation, objet de la base (`data/db/`).

## 4. SUIVI (facultatif depuis le 04/12/2026)

`suivi/<discussion>.md` (30 lignes max) n'est mis à jour que si l'état change, sans obligation de pousser à chaque étape ni de l'afficher. Format : `# SUIVI — <discussion> — AAAA-MM-JJ`, puis sections `## Fait`, `## En cours`, `## À faire`, `## Besoin d'Alexis` (seulement ce qu'Alexis seul peut faire, `docs/contexte/09-alexis-ordre-points-ouverts.md`), `## Demandes de modif du skill` ; section vide : `- rien`. Anciennes lignes « Fait » dans `suivi/archives/`.

## 5. Reprise d'un thread

Relire le rôle (`docs/PROMPTS_DISCUSSIONS.md`) et `suivi/<discussion>.md`, reprendre à « En cours ». Plus de compteur ni de message prêt à coller.

## 6. Économie de crédits

- Réponses courtes. Pas de reformulation de la demande, pas de résumé de ce qui vient d'être fait.
- Pas de recherche web si l'information est dans le projet, le dépôt ou la base.
- Lire seulement les fichiers et la partie de la base utiles à la tâche ; jamais les archives (`docs/archives/`, `suivi/archives/`) sauf besoin précis.
- Ce qui se répète se code (Python, GitHub Actions) au lieu d'être fait à la main par Claude.
- Autonomie : ne jamais demander à Alexis une information trouvable (dépôt, Projet, slagate.com, forum Netmarble, vidéos via le pipeline, web). Introuvable → hypothèse la plus prudente, marquée « à vérifier » avec sa source. Décision → proposer un choix par défaut et avancer ; Alexis peut refuser.
- Outils (`docs/contexte/01-projet-decisions.md`, « Outils Claude ») : aucun plugin ou skill tiers installé sans avoir lu son code ; les promesses d'économie de tokens ne comptent pas sans mesure.

## 7. Checklists de contrôle → `references/checklists.md`

À lire seulement pour contrôler : classements (étape 1), builds (étape 2), base de données (étape 3a), vidéos (étape 3b), site (étape 5).
