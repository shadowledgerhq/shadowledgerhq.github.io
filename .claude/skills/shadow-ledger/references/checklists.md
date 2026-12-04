# Shadow Ledger — checklists de contrôle (§7 du skill)

## 7. Checklists de contrôle

### Classements (étape 1)
- [ ] Toutes les vidéos ont une date de publication postérieure au dernier reset.
- [ ] Le boss / la saison visible correspond à la semaine (GB `Personal Record` : `Time Left in Season` cohérent avec la date de publication ; BOT : `S<n>-<w>` du titre = semaine attendue, aucune run classée en semaine de calcul).
- [ ] Une seule ligne par chaîne ; pas de ré-upload en double.
- [ ] GB (et POC avant le 19/11/2026) : total = somme des runs (GB : une run par groupe ; POC : une run par équipe) ; une seule run sûre est classée avec la note `une seule run`.
- [ ] POC depuis le 19/11/2026 : Rank Score sûr seulement si les contrôles a/b/c passent (Rank Score = 1e6 × (palier − 1 + progression) à ±100 ; progression = Team 1 % + Team 2 % ; contributions = `Total Contribution`) ; « Tier N » d'un texte compte seulement avec une marque POC ; l'élément est informatif.
- [ ] GB : chaque run classée a un écran Results filmé. POC et GB : `element` renseigné ou `null` ; aucun chasseur commun entre les deux runs d'une ligne (GB ; POC avant le 19/11 seulement : depuis, un chasseur commun aux 2 équipes = note seulement).
- [ ] POC avant le 19/11 : chaque run = SJW + successeur + 3 chasseurs.
- [ ] BOT : phases croissantes, dernière phase = chrono du bandeau = `Play Time`. GB : `Player's Score` + 6 `Hunter Rank` = `Final Score` ; `Total Rage Count` = groupe 1 + groupe 2.
- [ ] BOT trié du plus court au plus long ; POC (depuis le 19/11) : palier, puis Goal Progress, puis Rank Score ; les autres du plus haut au plus bas (GB : égalité de RC départagée par les dégâts).
- [ ] BOT et GB : un écran au contrôle échoué ne donne jamais un score ; chrono incomplet = intervalle, phases incomplètes = borne basse, jamais un chrono. GB : un dégât non contrôlé ne départage jamais une égalité de RC. GB : un Personal Record contrôlé (Total Rage Count = groupe 1 + groupe 2) prime sur un Results **filmé** de la même vidéo dont le RC est en conflit : il confirme le RC de ce groupe ; il ne classe jamais une run non filmée (SPEC_ETAPE1 §4.7).
- [ ] Rejets : une actualité n'est rejetée que sans écran de jeu ; un rejet sur le titre seulement pour un autre jeu.
- [ ] Les scores `exact: false` ou `a_verifier` sont signalés.
- [ ] Aucun écart improbable sans vérification (BOT, GB : score provisoire < 70 % de la médiane des provisoires, dès 5 lignes ; ailleurs : ex. score 10 fois au-dessus du 2e).

### Builds (étape 2)
- [ ] 10 builds par mode (×2 runs pour POC et GB) ou raison de l'absence.
- [ ] Chaque identifiant existe dans la base de données.
- [ ] Statut cohérent avec le champ `found`.
- [ ] Éléments interdits absents (interdit = règle `false` ; `null` = inconnu, jamais interdit).
- [ ] Un PowerPoint par vidéo du top 10 et par langue (FR, EN).
- [ ] Aucun élément complété à la main.

### Base de données (étape 3a)
- [ ] Nom FR et EN renseignés.
- [ ] Source et date de vérification présentes.
- [ ] Icône présente pour chaque objet.
- [ ] Version du jeu à jour après chaque patch.

### Vidéos (étape 3b)
- [ ] Script FR et EN passé au skill `anti-ai-writing` (aucune tournure « écrite par une IA »).
- [ ] Clip vertical : liste numérotée annoncée d'entrée, un plan toutes les 2 à 4 s, mot-clé en gros sous-titre, appel à l'action en fin.
- [ ] Chaque choix justifié ; les estimations signalées comme telles.
- [ ] Script FR et EN de même contenu.
- [ ] Intro 2 s et outro 5 s exactement (écran de fin) ; clip vertical : outro 3 s.
- [ ] `video.json` = source unique ; `script.md` en est généré, jamais modifié à la main.
- [ ] Contenu différent des vidéos des semaines précédentes.

### Site (étape 5)
- [ ] Textes FR et EN passés au skill `anti-ai-writing`.
- [ ] Affichage des pages contrôlé par Playwright (quand le contrôle existe).
- [ ] Classement de la semaine en ligne après chaque passage.
- [ ] Liens vers les vidéos sources et crédits des joueurs.
- [ ] Pages FR et EN identiques.
- [ ] Liens réseaux sur chaque page.