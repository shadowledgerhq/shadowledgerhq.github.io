# Contexte SLA — 08 Discussions, zones d'écriture, aiguillage (§7)

## 7. Discussions du Projet SLA

| # | Discussion | Rôle |
| --- | --- | --- |
| 1 | Étape 1 — Classements | Règles, contrôle des classements |
| 2 | Étape 2 — Builds | Règles, contrôle des builds, PowerPoint |
| 3 | Étape 3 — Theorycraft & vidéos | Analyses, scripts FR/EN, storyboards, spec du relevé de rotation |
| 4 | Étape 4 — Réseaux | Comptes, logo, posts, calendrier de publication |
| 5 | Étape 5 — Site | Contenu, design, pages |
| 6 | Prompt | Architecture, contexte, instructions, skill |
| 7 | Tâche planifiée | Contrôle automatique et rapports |
| 8 | Code | Scripts Python, workflows GitHub Actions — **dans Claude Code** (écrit dans le dépôt) |
| 9 | Base de données | Base du jeu (3a), banque d'icônes, cartes de chasseurs — **dans Claude Code** (écrit dans le dépôt) |

Les discussions d'étape décident **quoi** faire ; la discussion Code décide **comment** le coder. Code pousse toujours sur une branche `claude/…` (fusion automatique dans `main`).

Les discussions 8 et 9 se font dans Claude Code (claude.ai/code), **ouvertes directement sur le dépôt** `shadowledgerhq/shadowledgerhq.github.io` (choix du dépôt à la création de la session) : elles lisent `CLAUDE.md` et le skill du dépôt. Les autres se font dans le Projet SLA sur claude.ai. Prompts de démarrage : `PROMPTS_DISCUSSIONS.md`. Depuis le 04/12/2026, le chat central du Projet lance et coordonne les threads (`01-projet-decisions.md`).

### Droit de pousser (26/11/2026)

Toutes les discussions (1 à 9) écrivent elles-mêmes dans le dépôt, **chacune dans sa zone** :
- **Accès** : une discussion du Projet (1 à 7) demande l'accès en écriture au dépôt (`add_repo`, accès `push`) la première fois qu'elle doit écrire ; Alexis accepte une fois par session. Discussions 8 et 9 : ouvertes sur le dépôt.
- **Méthode** : clone superficiel, `git pull origin main`, branche `claude/<discussion>-<sujet>`, commit court en français, push. Le workflow `auto-merge-claude.yml` fusionne dans `main`. Pas de pull request. Rien laissé non poussé.
- **Hors de sa zone** : ne rien modifier ; signaler la demande au chat central, qui la confie au bon thread.

| Discussion | Zone d'écriture |
| --- | --- |
| 1 — Classements | `docs/SPEC_ETAPE1.md`, `docs/REFERENCE_ECRANS_*.md`, `docs/essais/` (classements), `suivi/classements.md` |
| 2 — Builds | `docs/SPEC_ETAPE2.md`, `docs/essais/builds/`, `docs/essais/composition/`, `suivi/builds.md` |
| 3 — Theorycraft & vidéos | `docs/SPEC_ROTATION.md`, `videos/`, `suivi/theorycraft.md` |
| 4 — Réseaux | `docs/reseaux/`, `suivi/reseaux.md` |
| 5 — Site | `docs/SPEC_SITE.md`, `site/` (pages, styles, textes ; ni `robots.txt` ni `noindex` retirés avant le lancement), `suivi/site.md` |
| 6 — Prompt | `docs/CONTEXTE.md`, `docs/PROMPTS_DISCUSSIONS.md`, `CLAUDE.md`, `.claude/skills/shadow-ledger/`, `suivi/prompt.md` |
| 7 — Tâche planifiée | `docs/controle/`, `suivi/tache-planifiee.md` |
| 8 — Code | `pipeline/`, `.github/`, `outils-pc/`, `exports/`, `data/` (sauf `db/` et `icons/`), `docs/archives/`, `docs/PC_ALEXIS.md`, `suivi/code.md` ; scripts de génération du site |
| 9 — Base de données | `data/db/`, `data/icons/`, `suivi/base-de-donnees.md` |

Les données produites par le pipeline (`data/runs/`, `data/builds/`, `data/rotations/`…) ne sont jamais modifiées à la main, par aucune discussion.
### Aiguillage : quelle discussion pour quelle demande

| Demande d'Alexis | Discussion |
| --- | --- |
| Règles de recherche YouTube, tris, calcul des scores, vérification d'un classement | 1 — Classements |
| Éléments d'un build, statuts, PowerPoint, vérification d'un build | 2 — Builds |
| Meilleure team, rotation (et son relevé), script ou storyboard d'une vidéo, voix off | 3 — Theorycraft & vidéos |
| Logo, profils, posts, Discord, calendrier de publication, monétisation | 4 — Réseaux |
| Pages, design, textes ou bugs d'affichage du site | 5 — Site |
| Organisation du projet, CONTEXTE.md, instructions, skill, nouvelle règle | 6 — Prompt |
| Contrôle automatique, rapports, horaires des passages | 7 — Tâche planifiée |
| Écrire ou corriger un script, un workflow, une erreur technique, installation | 8 — Code (Claude Code) |
| Données du jeu (chasseurs, armes, artefacts…), icônes, mise à jour après un patch | 9 — Base de données (Claude Code) |
