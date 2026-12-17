# CLAUDE.md — Shadow Ledger (Projet SLA)

**Règles prioritaires (allégées le 04/12/2026)**

- **Autonomie** : ne demande jamais à Alexis une information que tu peux trouver toi-même (dépôt, slagate.com, forum Netmarble, vidéos YouTube, recherche web). Si c'est introuvable : hypothèse la plus prudente, marquée « à vérifier » avec sa source, et continue. Pour une décision : propose ton choix par défaut et avance. « Besoin d'Alexis » = seulement ce que lui seul peut faire (`docs/contexte/09-alexis-ordre-points-ouverts.md`).
- **Aucun relevé manuel** : une donnée non relevée reste `null` ou « à vérifier ».
- **Économie de tokens** : réponses courtes ; lis l'index `docs/CONTEXTE.md` puis seulement la section utile ; jamais les archives sans besoin précis.
- **Plugins d'économie de tokens (17/12/2026)**, à utiliser d'office s'ils sont installés, sans attendre qu'on le demande : `token-saver` au début d'une session longue (sortie compacte, snapshot quand elle s'allonge) ; `token-shield` pour le cache, le choix /compact, /clear ou nouvelle session, et le modèle ; `headroom` ou `token-inspector:token-forecast` avant de lire un gros fichier ; `agentone-token-compression` pour les gros blocs (logs, JSON). Aucun rapport d'usage non demandé.
- Plus de compteur /15, de message prêt à coller, de boîtes `BOITE.md` (historique : `docs/archives/BOITE_jusqu_2026-12-04.md`) ni d'obligation de pousser un SUIVI à chaque étape. Le chat central du Projet coordonne ; une demande hors de ta zone lui est signalée.

Ce dépôt contient tout le projet Shadow Ledger d'Alexis : classements hebdomadaires, builds, base de données du jeu, theorycraft, vidéos et site web pour *Solo Leveling: Arise* (modes POC, BOT, GB ; HOTM arrêté le 28/11/2026, `docs/contexte/01-projet-decisions.md`).

## À lire en premier

- `docs/CONTEXTE.md` : index court de la référence du projet ; sections dans `docs/contexte/` (une seule à lire selon la tâche). Elle fait foi.
- `.claude/skills/shadow-ledger/SKILL.md` : conventions courtes ; formats JSON et checklists dans `references/` (à lire à la demande).
- `docs/PROMPTS_DISCUSSIONS.md` : rôle de chaque discussion.
- `suivi/<discussion>.md` : où en est chaque discussion. Reprendre à « En cours ».

Les threads s'ouvrent sur ce dépôt ; le chat central du Projet les coordonne. **Chaque thread n'écrit que dans sa zone** (`docs/contexte/08-discussions-zones.md`) ; hors de sa zone, il le signale au chat central.

## Règles permanentes

1. Réponds en français. Le contenu public (site, vidéos, posts) existe en français et en anglais.
2. Gratuit d'abord : tout ce qu'un outil ou un site gratuit peut faire (Python, GitHub Actions, yt-dlp, OCR…) se fait hors de Claude. Claude écrit le code, vérifie et rédige.
3. Économise les crédits : réponses courtes, pas de reformulation, pas de récapitulatif, recherche web seulement si nécessaire, ne lis que les fichiers utiles.
4. `suivi/<discussion>.md` : facultatif ; mets-le à jour seulement si l'état change (30 lignes max, format du skill).
5. Ne présente jamais une estimation comme un fait vérifié. Chaque donnée de jeu cite sa source et sa date de vérification.
6. Source principale des données et builds : slagate.com (autorisation de Sohoven obtenue). Autres sites seulement si l'info y manque ou est douteuse.
7. Si une demande contredit `docs/CONTEXTE.md`, signale-le et demande avant d'agir.
8. Une règle du skill à changer : propose-la au chat central, sans modifier le skill toi-même.
9. Si une demande relève d'une autre discussion (tableau « Aiguillage », `docs/contexte/08-discussions-zones.md`), ne la traite pas : signale-la au chat central en une ligne.

## Git

- Dépôt public : **aucun secret dans le code**. La clé YouTube est dans le secret GitHub `YOUTUBE_API_KEY`.
- Choix d'Alexis : tout est automatique. Travaille sur ta branche `claude/…`, committe et **pousse** après chaque étape terminée. Le workflow `.github/workflows/auto-merge-claude.yml` (ajouté par Alexis) fusionne aussitôt la branche dans `main`. N'ouvre pas de pull request et ne demande pas à Alexis de fusionner.
- Avant de modifier des fichiers, récupère `main` (`git pull origin main`).
- Si la fusion automatique échoue (conflit), récupère `main`, résous le conflit sur ta branche et pousse à nouveau.
- Ne laisse jamais de travail non poussé en fin de session.
- Messages de commit en français, courts : `db: ajoute les sets d'artefacts`, `suivi: base de données`.

## Commandes

- Avant pytest : `pip install opencv-python-headless` (sans OpenCV, 17 tests échouent à tort).
- Contrôle de la base : `python3 pipeline/check_db.py` (ajouter `--verbose` pour lister tous les avertissements). Code de sortie 1 s'il y a une erreur bloquante ; écrase `data/db/_rapport.md`. Lancé aussi par `.github/workflows/check-db.yml` à chaque push touchant `data/db/` ou `data/icons/`.
- Tests : `python3 -m pytest -q pipeline/tests` (ou chaque fichier `python3 pipeline/tests/test_<x>.py`).
- Pipeline étape 1 (stdlib, Python ≥ 3.9) : `python3 pipeline/etape1.py daily|weekly [--force] [--maintenant ISO]` (recherche YouTube + tri 1 + classement + rapport ; clé dans la variable `YOUTUBE_API_KEY`) ; `python3 pipeline/etape1.py classement [--semaine AAAA-MM-JJ]` ; `python3 pipeline/etape1.py relire [--semaine …]` (rejoue le tri 1 avec les règles actuelles, puis recalcule) ou `python3 pipeline/classement.py [AAAA-MM-JJ]` (recalcul seul).
- Paramètres de l'étape 1 : `pipeline/config/etape1.json` (requêtes, plages plausibles, quota, créneaux).
- pc.py (2000+ lignes) : le scinder en modules quand une spec touche ce fichier, sans changer son comportement, tests verts.
- Étape 2 (builds, SPEC_ETAPE2) : `python3 pipeline/builds.py [AAAA-MM-JJ] [--force]` (écrit `data/builds/<semaine>/…` + `_rapport.md`) puis `python3 pipeline/export_pptx.py [semaine] [--mode] [--sortie]` (`exports/<semaine>/builds/`, `pip install python-pptx opencv-python-headless`). Sur le PC : `python3 pipeline/pc.py builds [--semaine …] | [--video ID --mode bot]` (images de composition, `pipeline/composition.py`). Réglages (seuils par catégorie, masques, onglets, zones, extraction) : `pipeline/config/etape2.json`. Tests : `python3 pipeline/tests/test_etape2.py`.
- Rotation BOT (SPEC_ROTATION v2) : `py -3 pipeline\pc.py daily --video <ID>` relève la rotation des vidéos du top 3 BOT (`pipeline/config/rotation.json`, `version` à augmenter pour refaire) → `data/rotations/<semaine>/bot/<ID>.json` + `_rapport.md` ; diagnostic OCR dans `_crops/<ID>_ocr.json`. Tests : `python3 pipeline/tests/test_rotation.py`.
- Optimisation de la meilleure run (SPEC_OPTIM v2) : `python3 pipeline/optim/optim.py bot [--tirages N] [--rapide]` (leviers et hypothèses : `pipeline/config/optim.json`) → `videos/<semaine>/bot/optim/`. Tests : `python3 pipeline/tests/test_optim.py`.
- Analyse porte × mode HOTM : `python3 pipeline/analyse_porte_mode.py`.

## Carte du code (graphify)

- Pour une question sur le code, avant grep ou lecture de fichiers : `pip install -q graphifyy` puis `GRAPHIFY_BACKEND=none graphify extract . --code-only` (≈ 1 min, AST local, sans LLM ni clé ; sortie `graphify-out/`, ignorée par git). Ensuite `graphify query "<question>"`, `graphify path "<A>" "<B>"` ou `graphify explain "<concept>"`, et ne lis que les lignes repérées.
- Skills tiers ajoutés (marketing, grill-me, handoff, graphify) : `.claude/skills/SOURCES.md`.
