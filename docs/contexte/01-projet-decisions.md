# Contexte SLA — 01 Projet et décisions (§1-2)

## 1. Le projet en une phrase

**Shadow Ledger** recense chaque semaine les meilleures runs YouTube de *Solo Leveling: Arise* sur 3 modes (POC, BOT, GB ; HOTM arrêté le 28/11/2026), analyse les builds du top 10, publie un guide théorique par mode et diffuse le tout sur un site et sur les réseaux, en français et en anglais.

## 2. Décisions prises

| Sujet | Décision |
| --- | --- |
| Comptes Claude | Un seul compte (le compte payant). Le schéma à 8 comptes est abandonné. |
| Exécution | Le travail répétitif est fait par des scripts Python, pas par Claude. Claude écrit le code, vérifie les résultats et rédige. |
| Dépôt | Organisation GitHub gratuite `shadowledgerhq` (rattachée au compte perso d'Alexis), dépôt **public** `shadowledgerhq.github.io` (nécessaire pour GitHub Pages et GitHub Actions gratuits). Clés API en secrets GitHub, jamais dans le code. |
| Langues | Français et anglais partout (site, vidéos, posts). |
| Pseudo | Nom affiché « Shadow Ledger », identifiant **@shadowledger_hq** sur tous les réseaux (@shadowledgerhq était pris sur YouTube). GitHub reste `shadowledgerhq`. |
| Source des builds | slagate.com (portail fan FR de Sohoven). **Autorisation obtenue.** Autres sites seulement si l'info manque ou est douteuse. |
| Domaine | `shadowledgerhq.github.io` au début ; domaine personnel plus tard si le projet marche. |
| Autonomie | Les discussions trouvent elles-mêmes ce dont elles ont besoin ; Alexis ne fournit que ce que lui seul peut faire (section 9). Décision du 15/11/2026. |
| Aucun relevé manuel | Scores, builds, éléments autorisés, rotations : tout est relevé automatiquement par le pipeline. Une discussion n'écrit jamais « à relever à la main » ; une donnée non relevée reste vide ou « à vérifier ». Décision du 15/11/2026. |
| Rien de public avant le lancement | Site, réseaux et vidéos se **préparent** dès maintenant, rien n'est publié avant le feu vert d'Alexis. GitHub Pages coupé (Settings → Pages) ; déploiement du site seulement par `deployer-site.yml` (manuel) ; toutes les pages en `<meta name="robots" content="noindex">` + `site/robots.txt` « Disallow: / » (contrôle : `pipeline/check_site.py`), à retirer au lancement ; aucun script ne publie sur X, Discord, TikTok ou YouTube (test YouTube seulement en « Privé ») ; profils des comptes inchangés. Le dépôt reste public (Actions gratuites) mais n'est lié nulle part. Décision du 26/11/2026. |
| Lectures légères | Les spécifications ne sont que dans `docs/` du dépôt (plus de copie dans le Projet) : un **état actuel** court, l'historique des versions dans `docs/archives/`. Les archives (`docs/archives/`, `suivi/archives/`) ne se lisent qu'en cas de besoin précis. Décision du 26/11/2026. |
| Droit de pousser | Chaque thread écrit dans sa zone (`08-discussions-zones.md`). Décision du 26/11/2026. |
| Coordination (04/12/2026) | Le chat central du Projet coordonne tout ; Alexis passe par lui, y compris pour le code. Threads en Sonnet 5.5 par défaut, Opus seulement pour le theorycraft et le code difficile. Plus de compteur /15, de message prêt à coller, de SUIVI obligatoire à chaque étape ni de boîtes `BOITE.md` (historique : `docs/archives/BOITE_jusqu_2026-12-04.md`). Économie de tokens : lire l'index `docs/CONTEXTE.md`, puis seulement la section utile. |
| HOTM arrêté | Décision d'Alexis du 28/11/2026 : HOTM n'est plus suivi (ni classement, ni builds, ni vidéo, ni page, ni post X). Données de 2026-11-12 gardées en archive. Côté code : `modes_actifs` = [poc, bot, gb] et `modes_classement` sans hotm (`pipeline/config/etape1.json`) ; vidéo à indices HOTM seuls rejetée `mode_arrete`. Réactivation : remettre `hotm` aux deux endroits. |
| Outils Claude | Décision du 02/12/2026 (étude de 3 TikToks sur les outils Claude). **Adoptés** : skill `anti-ai-writing` (FR/EN, déjà disponible) sur tout texte public (scripts de vidéos, posts, textes du site) avant de pousser ; **Playwright** (gratuit, GitHub Actions) pour contrôler l'affichage des pages du site FR/EN, quand le site a du contenu. **Au lancement** : audit SEO (plugin déjà disponible) ; statistiques de visite (PostHog ou autre) seulement avec bandeau de consentement cookies (§4, étape 5). **Refusés** : plugins tiers qui promettent d'économiser des tokens (Ponytail, Caveman : gain non vérifié, code tiers avec accès au dépôt et aux secrets), Grill Me (contraire à l'autonomie), Perplexity, Composio, Videolens (doublons du web ou du pipeline), Firecrawl pour le pipeline (payant ; Python le fait gratuitement). Tout nouvel outil tiers : lire son code avant de l'installer. |
