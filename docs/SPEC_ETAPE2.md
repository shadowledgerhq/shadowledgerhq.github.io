# Spécification — Étape 2 : builds du top 10 et PowerPoint

**Version 20 — 06/12/2026 — état actuel.** (v20 : vote par colonne des artefacts, §2.1 ; builds lancés automatiquement par le PC boulot, `auto_pc` ; v19 : 16 vérités skill_1/skill_2, mesure du critère v18 ; v18 : compétences de SJW comptées par emplacement : ultime et QTE comptés, skill_1 et skill_2 facultatifs ; v17 : banque des compétences de SJW confirmée, méthode « famille de glyphe + élément » ; v16 : vérités terrain des compétences de SJW, test 28 corrigé ; v15 : compétences de SJW facultatives tant que leur reconnaissance n'est pas validée ; vérités terrain par Builds ; v14 : contrôle v13, inversion skill_1 / skill_2 au moment de la comparaison ; v13 : compétences de SJW, élément de la pastille obligatoire, glyphes dorés, contrôle de l'emplacement ; v12 : contrôle des builds 2026-11-12, `docs/essais/builds/controle-2026-11-12.md` : glyphe seul pour les compétences de SJW, masque du bandeau `편성 고정`, noyaux BOT, diagnostic « composition non filmée », images GB ; v11 : HOTM arrêté définitivement, décision d'Alexis du 28/11/2026 : mode, zones, onglets `hotm`/`hotm_sans_sjw`, preuve d'entraînement et tests retirés, numéros des tests gardés ; POC refonte : chasseur commun aux 2 équipes = note seulement, top 10 dans l'ordre palier / Goal Progress / Rank Score ; v10 : zones POC des 5 onglets validées sur les images auto 1920×1080, zone du numéro d'équipe, images d'une seule équipe par build ; v9 : une ligne classée rang 1-10 garde toujours son build ; v8 : top 10 mixte, champ `spec` = version de la spec.) Discussion 2 (Builds). Destinataire : discussion 8 (Code). Ce document donne les règles **en vigueur**, sans l'historique des décisions ; l'historique complet (v1 à v7, essais, captures) est dans `docs/archives/SPEC_ETAPE2_historique.md` (copie intacte). Un « (vN) » après une règle = version qui l'a introduite.
Sources des positions et écrans : captures BOT et POC (client JA, `docs/essais/composition/*_ja.png`), capture de SJW du 13/11/2026, images de composition extraites automatiquement (`docs/essais/composition/auto/`).
Références : `docs/CONTEXTE.md` §4 (étape 2), `docs/SPEC_ETAPE1.md`, `docs/REFERENCE_ECRANS_*.md`, `data/db/_schema.md`, `data/rules/<semaine>.json`, `pipeline/sjw.py`, `pipeline/export_excel.py`.
Marqueurs (mêmes sens qu'à l'étape 1) : **[À CONFIRMER]** = hypothèse codée en paramètre dans `pipeline/config/etape2.json` ; **[EN ATTENTE]** = info manquante, à coder en « non géré » propre (élément `null` + note, jamais une valeur inventée).

---

## 0. Principes

- **Builds analysés** : les lignes `rank` 1 à 10 (`confidence: sur`) de `data/runs/<semaine>/<mode>.json` (`poc`, `bot`, `gb`). Une ligne `rank: null` n'a pas de build.
- **Top 10 mixte (v8)** : les builds portent sur les `config.top` premières lignes du mode dans l'ordre du classement **en mêlant** les lignes classées (`rank`) et les lignes `a_verifier` (score provisoire), triées ensemble dans l'ordre du classement de l'étape 1 (BOT : chrono du plus court au plus long ; GB : RC du plus haut au plus bas ; **POC depuis le 19/11 (v11)** : palier, puis Goal Progress, puis Rank Score, du plus haut au plus bas, ordre de SPEC_ETAPE1 §9 point 2 v45 ; une ligne provisoire sans palier ni Goal Progress lus se place par son Rank Score provisoire ; POC avant le 19/11 : dégâts). Une ligne `a_verifier` reçoit `"line_provisional": true`, `rank: null`, `provisional_rank` (sa place dans cet ordre), `confidence: a_verifier`, note `ligne non classée (score provisoire)` ; PowerPoint : bandeau `CLASSEMENT PROVISOIRE` et rang `~n`. **Ligne classée prioritaire (v9)** : toute ligne `rank` 1 à 10 a toujours son build, même si des lignes provisoires de meilleur score la repoussent au-delà de la 10e place ; le top 10 mixte s'y ajoute (au plus 10 + nombre de lignes classées ainsi repoussées). Un build provisoire disparaît seulement si sa ligne sort de ce top 10 ou est rejetée — plus quand une autre ligne du mode devient classée (remplace la règle v4). Cas : BOT 2026-11-12, top 3 provisoire YSJFLd_OXww, a-923ClD9Rc, znpyCNWml3I devant la seule ligne classée Bi5TrN5d1_E.
- **Un build = une run** : un objet de `runs_detail[i]` donne un build `<run_id>-<i+1>.json`. POC et GB : 2 runs = 2 builds, éventuellement dans 2 vidéos différentes.
- **Où chercher** : dans la vidéo `runs_detail[i].video_id`, l'écran de composition (onglets) **avant** l'écran RESULT de la run (`t`). Si la vidéo contient 2 runs, on prend la composition située entre le RESULT précédent et celui de la run.
- **Reconnaissance** : par icône (OpenCV, comparaison avec `data/icons/<categorie>/`). Sur l'écran de composition, aucun nom n'est écrit ; les noms écrits des écrans hors composition sont lus par OCR (v3, §1.4 et §2.1), ainsi que les chiffres (niveaux, stats).
- **Ne rien inventer** : un élément non reconnu reste `null`. Un nom absent de la base s'affiche par son `id`, jamais traduit à la main.
- **Idempotent** : un build est recalculé à chaque passage tant que sa vidéo est `en_cours` ; un build `build_complet` n'est plus retraité.
- Paramètres réglables dans `pipeline/config/etape2.json`, pas dans le code.

## 1. Éléments à extraire, mode par mode

### 1.1 Éléments attendus
« oui » = attendu et compté dans le statut ; « règle » = dépend de `data/rules/<semaine>.json` ; « fac. » = facultatif (affiché s'il est trouvé, jamais compté) ; « — » = sans objet (clé `null`, pas de slide).

| Élément | Quantité | POC | BOT | GB |
| --- | --- | --- | --- | --- |
| SJW présent | 1 | règle | règle | règle |
| Armes de SJW | 2 | règle | règle | règle |
| Artefacts de SJW | 8 pièces | règle | règle | règle |
| Noyaux de SJW | 3 | règle | règle | règle |
| Stats de SJW | 10 + 5 | fac. | fac. | fac. |
| Compétences de SJW | 6 emplacements | règle ; skill_1/skill_2 fac. (v18) | règle ; skill_1/skill_2 fac. (v18) | règle ; skill_1/skill_2 fac. (v18) |
| Bénédictions | 8 | règle | règle | règle |
| Chasseurs | 3 (GB : 6) | oui | oui | oui (A1-3, B1-3) |
| Arme de chaque chasseur | 1 par chasseur | oui | oui | oui |
| Artefacts | 8 pièces par chasseur | oui | oui | oui |
| Noyaux | 3 par chasseur | oui | oui | oui |
| Stats | 10 + 5 par chasseur | fac. | fac. | fac. |
| Ombres | 3 | règle | règle | règle |
| Successeur | 1 | règle | règle | règle |
| Soutien de subjugation | 3 choix (1 par colonne) | fac. | — | — |
| Stats du successeur | 10 | fac. | fac. | fac. |
| Statues (v3) | 5 statues × 3 options | fac. | fac. | fac. |
| Gemmes (v3) | 5 couleurs + bonus | fac. | fac. | fac. |

- **Règles de la semaine** : SJW, compétences et bénédictions sont attendus si `rules.<mode>.sjw` (et `sjw_skills`, `blessings`) valent `true`. Ombres : `shadows`. Successeur : `successor`. Bloc du mode `null` → **[EN ATTENTE]** (§5). Pour le BOT, lire `modes.bot` (v10 de l'étape 1 : un seul classement).
- **Stats** : les 15 lignes `required: true` de `data/db/stats.json`, soit 10 stats et 5 attributs. La puissance de combat est facultative (info). Elles sont lisibles seulement si l'écran de stats du personnage est filmé (`REFERENCE_ECRANS_STATS.md`). **Décision d'Alexis (v2, 14/11/2026) : facultatives**, `config.stats_obligatoires = false`. Elles sont cherchées et affichées si l'écran est filmé, jamais comptées dans le statut. La puissance de combat de chaque personnage (onglet personnages) n'est pas une stat du build. **v3 : confirmé, toujours facultatives**, maintenant que l'écran de stats est connu (§1.4) : il n'apparaît que si le joueur l'ouvre.
- **Statues et gemmes (v3)** : **valables dans tous les modes** (confirmé par Alexis le 15/11/2026). Lues dans tout mode si l'écran est filmé, toujours facultatives, jamais comptées dans le statut.
- **Hors build pour l'instant** : les 8 icônes de compétences de chaque chasseur (décision d'Alexis v2 : « plus tard »), les stats principales et secondaires des pièces d'artefact, et le sens des pastilles de set. Voir §5.

### 1.2 Format JSON — `data/builds/<semaine>/<mode>/<run_id>-<n>.json`
Ce format remplace l'exemple du skill §3 (« Build »).

```json
{
  "spec": 9,
  "run_id": "poc-2026-11-12-XXXXXXXXXXX",
  "run_index": 1,
  "week": "2026-11-12",
  "mode": "poc",
  "gate": null,
  "rank": 1,
  "line_provisional": false,
  "provisional_rank": null,
  "player": "nom de la chaîne",
  "channel_id": "UC…",
  "video_id": "XXXXXXXXXXX",
  "t_result": 183,
  "t_composition": [4, 12],
  "team": 1,
  "element": "dark",
  "rules": {"week": "2026-11-12", "sjw": true, "sjw_skills": true, "blessings": true, "shadows": true, "successor": true},
  "status": "build_complet | build_partiel | pas_de_build",
  "confidence": "sur | a_verifier",
  "sjw": {
    "weapons": [{"id": "…", "level": null}, {"id": null, "level": null}],
    "artifacts": [{"slot": "helmet", "set_id": "…", "level": null}],
    "cores": [{"slot": "mind", "id": "…", "level": 25}],
    "stats": {"attack": 195607, "crit-rate": {"percent": 50.0, "rating": 19191}, "strength": 697},
    "skills": [{"slot": "skill_1", "id": "…", "level": 5}],
    "blessings": [{"id": "…", "level": 5}]
  },
  "hunters": [
    {"position": 1, "team_slot": null, "id": "…", "weapon": {"id": "…", "level": null},
     "artifacts": [], "cores": [], "stats": {}}
  ],
  "set_bonuses": {"sjw": [{"set_id": "…", "pieces": 4}], "hunter_1": []},
  "shadows": [{"position": 1, "id": "…"}],
  "successor": {"id": "…", "category": "successors | remnant_powers", "level": null, "stats": {}},
  "subjugation_support": null,
  "statues": [{"position": 1, "grade": "D", "options": [{"text_read": "…", "lang": "ja", "grade": "S", "id": null}]}],
  "gems": {"colors": [{"position": 1, "color": null, "level": 10}],
           "bonuses": [{"stat": "attack", "unit": "percent", "value": 12.0}]},
  "found": {"sjw": true, "sjw_weapons": true, "sjw_artifacts": false, "sjw_cores": true, "sjw_stats": false,
            "sjw_skills": true, "blessings": true, "hunters": true, "weapons": true, "artifacts": false,
            "cores": true, "stats": false, "shadows": true, "successor": true,
            "subjugation_support": null,
            "successor_stats": null, "statues": null, "gems": null},
  "counts": {"artifacts": "22/24", "cores": "9/9"},
  "found_at": {"hunters": {"tri": "tri-3", "t": [4, 6]}},
  "unmatched": [{"element": "cores", "owner": "hunter_2", "slot": "body", "best_id": "…", "score": 0.61, "crop": "…"}],
  "notes": "",
  "sources": [{"type": "video", "video_id": "XXXXXXXXXXX", "t": [4, 6, 8, 12]}]
}
```

Règles du format :
- **Identifiants** = `id` de la base (`hunters`, `weapons`, `artifact_sets`, `cores`, `shadows`, `successors`, `sjw_skills`, `blessings`, `subjugation_support`). Un `id` absent de la base est une erreur de contrôle.
- **Emplacements d'artefact** (8, dans cet ordre) : `helmet`, `chestplate`, `gloves`, `boots`, `necklace`, `bracelet`, `ring`, `earrings`. La pièce est reconnue par son icône `data/icons/artifact_pieces/<set_id>--<slot>.png`, d'où `set_id`. Un emplacement vide à l'écran donne `"set_id": null` avec la note `emplacement vide`, ce qui est différent de « non reconnu ».
- **Noyaux** : emplacements `mind`, `body`, `spirit` (champ `slot` de `cores.json`). Niveau lu si visible (`25`), sinon `null`.
- **Compétences de SJW** : 6 emplacements, déjà codés dans `pipeline/sjw.py` (`skill_1`, `skill_2`, `ultimate`, `qte_1`, `qte_2`, `qte_3`) ; `level` vaut `null` si aucun niveau n'est affiché.
- **Bénédictions** : 8 objets `{id, level}`.
- **Stats** : clés = `id` de `stats.json`. Valeur `raw` → entier. Valeur `percent_with_rating` → `{"percent", "rating"}`, lue au format `50% (19191)`. Une stat non lue est absente de l'objet.
- **`element` (v5)** : repris de `runs_detail[i].element` de l'étape 1 (light, fire, water, wind, dark ou `null`), jamais lu par l'étape 2 ; sert au titre de la slide 1 (« Run Feu » au lieu de « Groupe 1 » quand le groupe est inconnu).
- **GB** : `hunters` contient 6 entrées, `team_slot` vaut `"A1"` à `"B3"`, et `team` = groupe 1/2 de la run (repris de l'étape 1).
- **`set_bonuses`** : calculé par le code à partir des 8 pièces (nombre de pièces par set), jamais lu. Les paliers d'effet (2/4/8) viennent de `artifact_sets.json`.
- **POC** : `subjugation_support` = liste de 3 `id` (colonnes 1 à 3) ou `null`.
- **Statues (v3)** : 5 objets dans l'ordre de l'écran ; `grade` de la statue et de chaque option = lettre lue (`E`, `D`, `C`, `B`, `A`, `S`). Le texte de l'option est gardé tel qu'il est lu (`text_read`, `lang`) ; `id` reste `null` tant que la base n'a pas de catégorie statues (§5). Jamais de traduction.
- **Gemmes (v3)** : `colors` = 5 objets (`position` 1 à 5 dans l'ordre de l'écran, `color` = nom de couleur seulement si la base le définit, sinon `null`, `level` lu). `bonuses` = bonus totaux affichés, `stat` = `id` de `stats.json` (ATQ % → `attack`, PV % → `hp`, DEF % → `defense`, pénétration → `defense-penetration`, mana → `mana`), `unit` = `percent` ou `flat` selon l'affichage.
- **Successeur / puissance rémanente (v6)** : l'emplacement affiché `残影の力` à droite de la composition. Au BOT, c'est une **puissance rémanente** : `category: remnant_powers`, `id` dans `remnant_powers.json`, reconnue par sa carte (`data/icons/remnant_powers_cartes/`, seuil `portraits.min_corr_remanentes` = 12 **[À CONFIRMER]** : bruit mesuré ≤ 6, bonne carte à 7 seulement sur une capture 720p, à revoir sur vraies vidéos 1080p). Autres modes : `category: successors` tant qu'aucune capture ne montre le contraire **[À CONFIRMER]**. La slide 7 s'intitule « Puissance rémanente / Remnant Power » quand `category` = `remnant_powers`.
- **Stats du successeur (v3)** : `successor.stats`, même format que les stats des personnages.
- **`found`** : `true` = complet ; `false` = attendu mais incomplet ; `null` = non attendu ou facultatif non trouvé. `counts` = nombre trouvé / nombre attendu pour les éléments multiples.
- **`unmatched`** : icônes vues mais non reconnues (score sous le seuil, §2.1). On garde le meilleur candidat et le recadrage (`data/builds/<semaine>/<mode>/_crops/…png`, non publié). Elles ne comptent pas comme trouvées.

### 1.3 Écran de composition (v2)

L'écran de composition (`編成` en JA, titre de mode `プレイヤーモード` / `플레이어 모드` / `ハンターモード`) est le même pour tous les modes vus. Les **onglets** sont les icônes de la colonne verticale à gauche. Chaque onglet change le contenu des colonnes des personnages ; **ombres** (`影の権能`, 01 en grand, 02 et 03 en bandeau) et **successeur** (`残影の力`, niveau et puissance) restent visibles à droite sur tous les onglets.

| Onglet (clé config) | Contenu par personnage | BOT (vu) | POC | GB |
| --- | --- | --- | --- | --- |
| 1 `personnages` | Carte du personnage (illustration pleine carte, élément, SSR, niveau, puissance) ; armes : SJW 2 cartes, chasseur 1 carte | oui | oui (doc) | [EN ATTENTE] |
| 2 `artefacts` | 8 pièces (grille 2 × 4) ; pastilles de chiffre au-dessus des 2 colonnes | oui | oui (doc) | [EN ATTENTE] |
| 3 `competences` | SJW : 6 icônes ; chasseur : 8 icônes hexagonales (1re = « i ») | oui | oui (doc) | [EN ATTENTE] |
| 4 `benedictions` | SJW : 8 icônes `+n` | oui | oui (doc) | [EN ATTENTE] |
| 5 `noyaux` | 3 noyaux (haut → bas : `mind`, `body`, `spirit`) | oui | oui (doc) | [EN ATTENTE] |

- « oui (doc) » = mêmes onglets d'après `REFERENCE_ECRANS_POC.md`, **zones à calibrer** sur des captures du mode (§5, point 1). Les clés d'onglet sont les mêmes dans tous les modes ; `config.onglets.<mode>` = cette liste (remplace les listes par personnage de la v1).
- **Fenêtres hors onglets** (facultatives) : POC `토벌 정비` → soutien de subjugation. Clé d'onglet `subjugation`.
- **GB (v20, 06/12/2026)** : écran calé sur rKg3N0mbB1s (EN) et dBlrS78-zmA (RU) : SJW à gauche, Team A = hunter_1-3 et Team B = hunter_4-6 en 2 colonnes de 3 cartes horizontales, successeur à droite, pas d'ombres. Zone `carte` = carte entière (reconnaissance par carte, jamais apprise). Calés : armes de SJW, chasseurs, armes, successeur, artefacts de SJW, compétences de SJW, bénédictions. **Non calés** : artefacts des chasseurs (l'onglet montre une équipe à la fois, carrousel Team A / Team B) et noyaux (aucune image) : `found` reste `false`, donc au mieux `build_partiel`.
- **Composition après le résultat (v20)** : si rien n'est vu avant le résultat de la dernière run de la vidéo, on cherche `extraction.fenetre_apres_s` s après (note `composition filmée après le résultat`).
- **Arme relue (v20)** : une arme exclusive d'un autre chasseur que celui reconnu, ou la même arme exclusive lue sur plusieurs chasseurs, est écartée (note) ; l'arme propre du chasseur reconnu est relue seule.
- **Relecture sans téléchargement (v20)** : `python3 pipeline/builds.py <semaine> --images-gardees` relit les images de `docs/essais/composition/auto/` (une image n'est prise que dans la fenêtre de sa run).
- **Zones POC (v10)** : les zones actuelles de `zones.poc` (personnages calé le 14/11, artefacts, compétences de SJW, bénédictions et noyaux calés le 15/11 sur du JA 1600×900) **tombent juste, sans retouche**, sur les 9 images auto 1920×1080 de `docs/essais/composition/auto/poc/` (2AJljDc_nN4, client EN, 5 onglets ; zFsAGI_xyOQ, client KR, 4 onglets sans noyaux) : 8 pièces × 4, 6 compétences de SJW, 8 bénédictions, 3 noyaux × 4, armes, visages, ombres 01-03, successeur. Contrôle à l'œil par Builds (cadres tracés sur les images). Les fractions valent pour tout écran 16:9 ; autre format → note `format non standard`, pas de lecture. Compétences des chasseurs : non lues (§5, « plus tard »). Subjugation : zones toujours non définies (aucune image).
- **Numéro d'équipe (v10, POC)** : libellé en bas de l'écran, à gauche du score (`Team 1` EN, `1팀` KR, `パーティ2` JA). Zone `zones.poc.<onglet>.equipe.label` = **[0,35 ; 0,90 ; 0,44 ; 0,96]** sur chaque onglet (même place partout), lu par OCR : chiffre 1 ou 2, sinon `null`. Règle : une image de composition n'est gardée pour le build de `runs_detail[i]` que si son équipe lue = `runs_detail[i].team` ; équipe illisible → image gardée seulement si toutes les images retenues pour ce build sont aussi illisibles (sinon écartée), note `équipe de la composition non lue`. Les votes (§2.1) ne mélangent jamais des images de deux équipes. Cas réel : 2AJljDc_nN4, images classées sous t = 232 : artefacts et compétences en `Team 1`, noyaux en `Team 2` (autre successeur) : l'extraction a mélangé les deux équipes. Depuis la refonte (19/11), `runs_detail` contient les Results Team 1 et Team 2 du palier (SPEC_ETAPE1 §9) : 2 builds par ligne, un par équipe, chacun avec les images de son équipe. `team` du run `null` → toutes les images, note `équipe de la run inconnue`.
- **Image d'extraction (v10)** : 2AJljDc_nN4_artefacts_232 est prise en plein fondu (cartes à demi transparentes). L'image enregistrée dans `auto/` doit être celle gardée pour la lecture, pas une image de transition : écarter une image dont l'onglet actif est vu mais dont la netteté (variance du laplacien de la zone des colonnes) est < 50 % de la meilleure image du même onglet **[À CONFIRMER]**.
- **Reconnaissance v12** (contrôle du 29/11, `docs/essais/builds/controle-2026-11-12.md`) **[À CONFIRMER, réglable dans la config]** :
  - **Compétences de SJW** : comparaison sur le **glyphe blanc seul** : masques `masques.sjw_skills` = [0, 0, 0.35, 0.6] (pastilles élément + rune), [0.75, 0.25, 1, 0.75] (`+n`), [0, 0.8, 1, 1] (points) ; puis seuil de luminosité (pixels > 200 sur 255 = glyphe, le reste = fond) sur la tuile **et** sur l'icône de la banque (gemme), comparaison des deux masques binaires (IoU ou corrélation). L'élément de la pastille sert à départager deux icônes au même glyphe (variantes de rune `<compétence>--<rune>`). Rien de reconnu → `null`, jamais deviné.
  - **Contrôle v12 (29/11, discussion 2, `poc_competences_ja.png`) : les 3 reconnaissances sont fausses.** `skill_2` = rune--cold-ice : l'icône est eau, la tuile est feu (glyphe : traits horizontaux, qui ressemble plutôt à dagger-toss--detonation) ; `skill_1` = dagger-toss--detonation : la tuile montre un éclat entouré d'un anneau, pas des traits ; `qte_3` = qte--frappe-de-glace : l'icône est eau avec un X, la tuile montre un tourbillon doré. Les 3 `null` sont corrects. Une fausse reconnaissance est pire qu'un `null` : v13 obligatoire avant tout build publié.
  - **v13, élément de la pastille = filtre obligatoire** (plus seulement un départage) : couleur dominante de la pastille en haut à gauche de la tuile (fraction [0, 0, 0.3, 0.3]) → élément (feu rouge, eau bleu, vent vert, lumière jaune, ténèbres violet ; seuils de teinte **[À CONFIRMER]**) ; seules les icônes de la banque de même élément (pastille de l'icône, ou champ `element` de la base) sont candidates. Pastille illisible ou neutre (gris : QTE, ultimate) → pas de filtre.
  - **v13, glyphes dorés** (QTE, certaines compétences) : glyphe = pixels clairs **en valeur HSV** (V > 200) et peu sombres, pas seulement blancs ; la luminosité seule (> 200) perd les glyphes dorés et orangés.
  - **v13, emplacement** : vérifier que le recadrage de `skill_1` est bien la tuile `zones.poc.competences.sjw.skills.skill_1` : sur `poc_competences_ja.png`, la tuile `skill_2` porte le glyphe de traits que le code a attribué à `skill_1` (inversion possible entre les deux emplacements dans le code ou le test).
  - **Contrôle v13 (29/11, discussion 2)** : zéro fausse reconnaissance, bon. Candidats sous le seuil jugés à l'œil (tuiles de `poc_competences_ja.png`, icônes de `data/icons/sjw_skills/`) : `qte_1` = qte--foulee-de-lombre (0,55) **juste** (flèche-éclair dorée, même dessin) ; `qte_3` = qte--foulee-de-lombre (0,50) faux (tourbillon doré). **Les deux meilleurs candidats de skill_1 et skill_2 sont croisés** : la tuile `skill_2` (traits horizontaux) ressemble à dagger-toss--bombardment, proposé pour `skill_1` ; la tuile `skill_1` (éclat avec anneau tournant) ressemble à double-slash--flame-slash (tourbillon), proposé pour `skill_2`. Les zones sont justes (Code l'a vérifié) : l'inversion se produit donc **entre le recadrage et l'écriture du résultat** (ordre des tuiles, tri par position, index décalé). **v14** : test qui recadre directement la zone `skill_2` de l'image et vérifie que son meilleur candidat est dagger-toss--bombardment et non double-slash--flame-slash ; corriger l'inversion. Seuil `seuil_icone.sjw_skills` 0,55 inchangé (qte_1 juste à 0,55, qte_3 faux à 0,50).
  - **v15 (décision de Builds, 29/11)** : la comparaison par masques ne distingue pas les compétences de SJW (Code, v14 : glyphe de l'écran ~2× plus grand que celui de la banque, éclats du fond de combat). En attendant une méthode validée : (1) `sjw_skills` est **facultatif** (comme les stats : affiché s'il est reconnu, jamais compté dans le statut), note de build `compétences de SJW non lues (méthode en cours)` ; (2) garde-fou inchangé : seuil 0,55 + écart 0,05, sinon `null` ; (3) Builds fournit des **vérités terrain** dans `docs/essais/builds/verites_sjw_skills.json` (`[{"image": "<chemin>", "slot": "skill_1", "id": "<id de la base>"}]`, au moins 15 tuiles sur plusieurs images auto) ; Code n'adopte une nouvelle méthode (contours, ORB…) que si elle reconnaît au moins 80 % de ces tuiles sans aucune fausse reconnaissance ; alors `sjw_skills` redevient « règle » (§1.1).
  - **v16, vérités terrain** : `docs/essais/builds/verites_sjw_skills.json`, 14 tuiles sur 4 images (3 confiance forte, 11 moyenne ; ids vérifiés dans `data/db/sjw_skills.json`). Constats pour la méthode : la **pastille d'élément de l'icône de la banque = élément de la variante** (`<compétence>--<rune>`), d'où le filtre v13 ; familles de glyphes : étoile-shuriken = `rune--*-kick`, éclat à griffes en anneau = ultimes `rune--heaven-annihilation` (feu) / `surging-tide` (eau) / `stormrage` (vent) / `void` (ténèbres), anneau en orbite = `deaths-dance--*`, soleil = QTE `violent-orage` (vent) / `surtension` (feu)… ; les QTE sont **dorés à l'écran et blancs dans la banque**. Les traits horizontaux (`skill_2`) restent ambigus (dagger-toss ou runes à traits) : aucune vérité. **Correction du test 28** : sur `poc_competences_ja.png`, `skill_1` = deaths-dance--wildfire (et non double-slash--flame-slash) ; `skill_2` : pas d'attente. Critère d'adoption d'une méthode (v15) : ≥ 80 % des 14 tuiles, les 3 « forte » obligatoires, zéro fausse reconnaissance sur ces tuiles et sur les tuiles ambiguës (qui doivent rester `null` ou dans leur famille).
  - **v17, réponse à Code (29/11)** : la banque est **juste**. Comparé à l'œil sur 3 images (`poc_competences_ja.png`, 2AJljDc_nN4, zFsAGI_xyOQ, tuile `ultimate`) : `rune--heaven-annihilation` (feu), `rune--surging-tide` (eau) et `rune--void` (ténèbres) ont **exactement le même dessin** que la tuile (poing à griffes dans un anneau). Différence : sur l'écran le glyphe remplit environ 70 % de la tuile, dans la banque environ 45 % de l'icône ; et le fond de combat ajoute des éclats blancs. Les variantes d'une même compétence ont toutes le même glyphe et ne diffèrent que par l'élément.
  - **v17, méthode proposée « famille + élément »** : (1) regrouper les 86 icônes en **familles de glyphe** (icônes au glyphe identique, `<compétence>--*` et groupes de runes de même dessin), par corrélation des glyphes banque contre banque, seuil **[À CONFIRMER]** ; (2) reconnaître la **famille** sur la tuile : glyphe recadré à sa boîte englobante des deux côtés (tuile et banque), mis à la même taille, composantes connexes de petite taille ou loin du centre retirées (éclats du fond), comparaison contre un représentant par famille ; (3) choisir la **variante par l'élément de la pastille** (v13). Pastille grise : variante `null`, famille notée dans `notes` (`famille <id> sans élément`). Même critère d'adoption qu'en v16 (≥ 80 % des 14 vérités, les 3 « forte », zéro fausse). Le seuil 0,55 de `foulee-de-lombre` (3e tuile à 0,549) peut passer à 0,54 pour les QTE si zéro fausse sur les 14 **[À CONFIRMER]**.
  - **v17 codée (Code, 29/11)** : méthode `famille` (`pipeline/sjw_glyphes.py`) : 12/14 vérités justes, 0 fausse, 4/4 « forte » ; pastille 14/14. Limites : 1 `skill_1` sur 3 lu, aucun `skill_2` ; ultimes et QTE à élément unique acceptés surtout par l'élément (dessin peu vérifié).
  - **v18, statut par emplacement (décision de Builds)** : `ultimate`, `qte_1`, `qte_2`, `qte_3` comptent dans le statut (« règle ») ; `skill_1` et `skill_2` restent **facultatifs** tant qu'ils n'atteignent pas, sur au moins 10 vérités de ces emplacements, ≥ 80 % justes et zéro fausse. Sinon tous les builds avec SJW seraient `build_partiel` à cause d'une limite de la lecture, pas d'un manque de la vidéo. Note `compétences de SJW non lues (méthode en cours)` seulement pour `skill_1`/`skill_2`. Config **[À CONFIRMER]** : `sjw_skills_facultatif` = `["skill_1", "skill_2"]` (liste d'emplacements ; `true` = tous, `false` ou `[]` = aucun). Lecture acceptée « par l'élément » avec un dessin faible (corrélation < 0,30 et < 30 points SIFT) : `id` gardé, note `compétence <slot> : lue surtout par l'élément`.
  - **v18 codée (Code, 29/11)** : `sjw_skills_facultatif` = `["skill_1", "skill_2"]`, seuils de lecture faible dans `sjw_skills_v17.faible_corr` / `faible_sift`, test 29 ; mesure 12/14, 0 fausse.
  - **v19, vérités skill_1/skill_2 (Builds, 29/11)** : 16 tuiles ajoutées à `verites_sjw_skills.json` (`"recadrage": true` = l'image est déjà la tuile, recadrages `data/builds/2026-11-12/<mode>/_crops/` du passage spec 11) : 8 × `rune--darkness-obliteration-kick` et 6 × `rune--silent-strike` (BOT, ténèbres), `rune--torrent-cleave` et `rune--veiled-strike` (POC zFsAGI_xyOQ, eau). Familles : étoile-shuriken = `rune--*-kick` (parent `piercing-thrust`) ; trait long barré d'éclats = `phantom-strike` (une variante par élément), à ne pas confondre avec `dagger-toss` (lame + éclair). **À faire (Code)** : (1) `diag_sjw_skills.py` sur les 32 tuiles, résultat par emplacement ; (2) si `skill_1`/`skill_2` ≥ 80 % justes sur leurs 21 vérités et zéro fausse sur toutes : `sjw_skills_facultatif` = `[]` ; sinon inchangé, avec la liste des tuiles manquées ; (3) ne régler aucun seuil sur ces seules tuiles (14 sont de 2 glyphes ténèbres) ; les recadrages de 2AJljDc_nN4 `skill_1`/`skill_2` sont vides (chemise, pas de tuile) : à signaler dans le rapport, pas une vérité. `spec_version` = 19.
  - **Bandeau `편성 고정`** (formation imposée, POC client KR) sur les cartes d'armes : masque `masques.weapons_poc` = [0, 0.5, 1, 0.7] de la carte ; détecté par OCR (`편성 고정`, `Fixed`…) → note `formation imposée` (information, pas une erreur).
  - **Noyaux BOT** : `images bot/noyaux absentes` sur les 8 vidéos lues alors que l'onglet est vu en POC : vérifier la détection de l'onglet `noyaux` en BOT (libellé, position, fenêtre `pas_fin_s`) sur 5MI-RLj7FSk, Lt84IhMjBvM, a-923ClD9Rc.
  - **Diagnostic « composition non filmée »** : pour chaque vidéo concernée, enregistrer dans `docs/essais/composition/auto/<mode>/_non_vu/<video_id>_<t>.jpg` les 5 images au meilleur score de `analyser_image` (même sous le seuil), réduites à 960 px, pour que la discussion 2 tranche : vraie absence ou détection manquée.
  - **GB** : extraire et enregistrer les images de composition GB dans `auto/gb/` avec la détection des autres modes (mêmes onglets supposés **[À CONFIRMER]**), même sans zones (`composition GB non décrite` reste la note) ; la discussion 2 y définira les zones (6 chasseurs, équipes A et B).
- **Propriétaires** (`zones.<mode>.<onglet>.<propriétaire>.<élément>`, structure de la discussion 8 confirmée) : `sjw`, `hunter_1` à `hunter_3` (GB : `hunter_a1` … `hunter_b3`), `shadows`, `successor`. Ombres et successeur : lus sur chaque onglet, vote entre onglets (§2.1).
- **Artefacts, ordre des 8 tuiles** (lu sur la capture BOT, chasseur 1 et SJW) : colonne gauche = armure, colonne droite = accessoires.

| Ligne | Colonne gauche | Colonne droite |
| --- | --- | --- |
| 1 | `helmet` | `necklace` |
| 2 | `chestplate` | `bracelet` |
| 3 | `gloves` | `ring` |
| 4 | `boots` | `earrings` |

  Chaque tuile porte un cadre jaune, `+20`, un cadenas et `Lv.120` en bas : ces zones sont masquées pour la comparaison (§2.1). Pastilles `1` / `2` au-dessus des colonnes : sens non interprété, non lues.
- **Compétences de SJW, 6 icônes en 2 colonnes** sur l'illustration de SJW (capture du 13/11 avec les libellés SKILL / ULTIMATE / QTE, et capture BOT : même disposition) :

| Position | Colonne gauche (sur le corps) | Colonne droite (grandes icônes) |
| --- | --- | --- |
| haut | `ultimate` | `qte_3` |
| milieu | `skill_2` | `qte_2` |
| bas | `skill_1` | `qte_1` (pas de niveau affiché) |

  Les « 3 grandes icônes à droite » vues par la discussion 8 sont donc les QTE ; les 3 compétences sont à gauche, en partie sur l'illustration. Niveau `+n` lu à côté de chaque icône (`level: null` si absent).
- **Bénédictions** : 8 icônes `+n` sur SJW, ordre de lecture haut → bas, gauche → droite ; l'ordre n'a pas de sens de jeu (liste non ordonnée dans le JSON).

### 1.4 Écrans hors composition (v3)

Ces écrans s'ouvrent depuis le jeu (fiche d'un personnage, menus du mode). Ils ne sont filmés que par certains joueurs : tout ce qu'ils donnent est **facultatif** (jamais compté dans le statut), sauf quand ils confirment un élément attendu déjà cherché sur la composition (voir « Fiche de SJW »). Chaque écran est reconnu par ses libellés (`config.ecrans.<ecran>.libelles.<langue>`, au moins 2 libellés lus), comme les écrans de l'étape 1.

| Écran (clé config) | Libellés JA (vus) | Contenu lu | Va dans |
| --- | --- | --- | --- |
| `fiche_sjw` | nom du joueur (ex. `水篠旬`), `SKILL 01`, `SKILL 02`, `ULTIMATE SKILL`, `QTE 01`-`03`, `筋力`, `活力`, `速度`, `知能`, `感覚` | attributs (5) ; 6 compétences **avec leur libellé** et `+n` ; 8 bénédictions (2 lignes de 4) ; 2 armes avec **nom écrit**, niveau et étoiles | `sjw.stats` (attributs), `sjw.skills`, `sjw.blessings`, `sjw.weapons` |
| `stats` | `能力値情報`, `全体`, `武器`, `アーティファクト`, libellés des 10 stats | onglet `全体` seulement : 10 stats au format `88.32% (28905)` ; **nom du personnage écrit** sur sa carte (ex. `クリストファー・リード`) | `stats` du propriétaire (SJW, chasseur ou successeur, trouvé par le nom) |
| `statues` | `彫像` | 5 statues : grade (ex. D, E, C, B, B), 3 options chacune avec texte et grade E à S | `statues` |
| `gemmes` | `宝石情報` | 5 couleurs avec niveau ; bonus totaux (ATQ %, PV %, DEF %, pénétration, mana) | `gems` |
| `subjugation` | `討伐支援` (KR `토벌 지원`) | 9 choix en 3 colonnes ; on garde le choix sélectionné de chaque colonne (1/1) | `subjugation_support` (3 `id`) |

- **Correspondance des stats (libellés JA lus)** : `HP` → `hp`, `魔力` → `mana`, `攻撃力` → `attack`, `精密度` → `accuracy`, `防御力` → `defense`, `クリティカル率` → `crit-rate`, `クリティカルダメージ` → `crit-damage`, `クールタイム短縮` → `cooldown-reduction`, `防御力貫通` → `defense-penetration`, `ダメージ増加` → `damage-increase`. Attributs (fiche de SJW) : `筋力` → `strength`, `活力` → `vitality`, `速度` → `agility`, `知能` → `intelligence`, `感覚` → `perception`. Libellés KR : `REFERENCE_ECRANS_STATS.md`. Autres langues **[EN ATTENTE]**. Table dans `config.ecrans.stats.libelles`.
- **Rattachement au build** : un écran hors composition appartient à la run dont la composition le précède ou le suit dans la même vidéo, sans autre écran RESULT entre eux. Vidéo à 2 runs (POC) : si le rattachement est ambigu, l'écran est rattaché aux deux builds avec la note `écran commun aux 2 runs : <ecran>`.
- **Stats d'un chasseur** : le nom lu donne l'`id`. Si ce chasseur est déjà dans `hunters` (reconnu sur la composition), ses stats y vont. S'il n'y est pas, il est ajouté avec `position: null` (place sur la composition inconnue), note `chasseur trouvé par l'écran de stats`, et compte comme chasseur trouvé. Nom non reconnu : stats gardées dans `unmatched` (`element: stats`, `text_read`).
- **Fiche de SJW et composition** : les compétences lues sur la fiche portent leur libellé ; elles **priment** sur la position déduite de la composition (§1.3). Même règle pour les armes et les bénédictions : deux sources concordantes renforcent le vote, deux sources en désaccord → `confidence: a_verifier`, note `fiche/composition en désaccord : <élément>`.
- **Écrans de statues et de gemmes des autres langues** : **[EN ATTENTE]** de captures.

## 2. Statuts

### 2.1 Élément trouvé (v2 : banque actuelle seulement, décision d'Alexis du 14/11/2026)
On compare avec les icônes actuelles de `data/icons/` (pas de banque de variantes vues en jeu). Pour limiter les erreurs :
- **Masque** : dans chaque tuile, on ignore les zones de surimpression du jeu (cadre, fond de rareté, `+20`, `Lv.120`, cadenas, pastille d'élément). Zones de masque en fractions de la tuile dans `config.masques.<categorie>` **[À CONFIRMER]**.
- **Candidats réduits** : une tuile n'est comparée qu'aux icônes de sa catégorie **et de son emplacement** (pièce `helmet` → les 40 icônes `*--helmet.png` ; noyau `mind` → noyaux `slot: mind` ; compétence `qte_n` → `sjw_skills` de type QTE si la base le précise ; arme de chasseur → armes `hunter_id` = ce chasseur d'abord).
- **Seuils par catégorie** : `config.seuil_icone.<categorie>` (défaut 0,55, calibré sur les noyaux) et `config.ecart_icone` = 0,05 avec le 2e candidat. Sous le seuil → `unmatched`.
- **Vote par colonne des artefacts (v20)** : un set se porte par colonne de 4 (armure : casque, plastron, gants, bottes ; accessoires : collier, bracelet, bague, boucles). Le set nettement en tête sur les 4 emplacements d'une colonne complète les emplacements **non reconnus** seulement (seuils `config.vote_colonne_artefacts` **[À CONFIRMER]**) ; une pièce reconnue seule n'est jamais changée ; complété = reconnaissance faible (`a_verifier`), note `set complété par la colonne : <slot> (<propriétaire>)`.
- **Bande de doute** : un résultat entre le seuil et `config.seuil_sur.<categorie>` (défaut seuil + 0,10) est gardé, mais le build passe en `confidence: a_verifier`, note `reconnaissance faible : <élément>`.
- **Vote** : un emplacement lu sur plusieurs images (même onglet à plusieurs instants, ou ombres/successeur sur plusieurs onglets) → vote majoritaire ; égalité → `null` + note `conflit : <élément>`. Pièces d'artefact : un set est en général porté par 2, 4 ou 8 pièces ; une pièce isolée d'un set différent de ses voisines garde sa valeur mais ajoute la note `pièce isolée : <slot>`.
- **Reconnaissance par le nom écrit (v3, prioritaire)** : quand un nom est écrit à l'écran (armes de la fiche de SJW, nom du personnage sur l'écran de stats ou sur sa fiche), on le lit par OCR et on le compare aux noms de la base (`name.ja`, `name.ko`, `name.en`, `name.fr`). Comparaison après normalisation (NFKC, sans espaces, sans `・`, `·`, casse ignorée) : égalité exacte → trouvé (`found_by: name`) ; ressemblance ≥ `config.seuil_nom` = 0,90 **[À CONFIRMER]** et un seul candidat → trouvé, note `nom approché : <lu>` ; sinon `unmatched` avec le texte lu. Le nom prime sur l'icône ; s'ils diffèrent → `a_verifier`, note `nom/icône en désaccord`. Nécessite `name.ja` et `name.ko` dans la base (§5, point 15).
- **Cartes de référence (v5, prioritaires)** : `data/icons/hunters_cartes/<id>.png` et `data/icons/shadows_cartes/<id>.png` = carte recadrée telle qu'affichée sur l'onglet `personnages`, identité tirée de la base. Comparaison SIFT + RANSAC (déjà codée) ; seuils `portraits.min_corr` / `min_corr_ombres` (25) **[À CONFIRMER]**. La carte l'emporte sur l'icône (note `<élément> reconnu par sa carte, icône lue : <id>`). Ordre de priorité : nom écrit > carte > icône. Une carte ne remplace pas la banque : elle est fournie par la discussion 9 (slagate.com ou source citée), ou **apprise par le pipeline (v6) seulement quand un nom écrit a été lu** (écran de stats) et rattaché à une position de la composition : la carte de cette position est enregistrée dans `hunters_cartes/` (`portraits.apprendre`, jamais écrasée), note `nom écrit ≠ icône lue` si l'icône disait autre chose. Jamais d'apprentissage sans nom écrit. **Tenues alternatives (v7)** : un chasseur peut avoir plusieurs cartes, `<id>.png` (tenue de base) et `<id>--tenue<N>.png` ; l'identifiant est la partie avant `--`. On garde le meilleur score par chasseur ; le contrôle d'écart avec le 2e candidat se fait entre chasseurs différents, jamais entre deux cartes du même chasseur. Une carte de tenue n'est ajoutée que si l'identité vient d'une source citée ou d'un nom écrit (même règle que les autres cartes). Recadrages non reconnus : 480 px, carte entière pour un chasseur (`config.crops`), pour que la discussion 9 identifie les manquants.
- **Icônes non reconnues** : sans nom ni carte, l'élément reste `unmatched` (portraits, armes, successeur). Le rapport liste les recadrages non reconnus par catégorie pour que la discussion 9 ajoute les cartes manquantes.
- **Chasseurs** : la banque contient des portraits, l'écran montre l'illustration pleine carte. On compare la zone du visage (haut de la carte, `config.zones.<mode>.personnages.<propriétaire>.hunter_face`). Si cela ne passe pas le seuil → `unmatched` (pas de déduction par l'arme ou l'élément).
- Icône absente de la banque (`icon: null` dans la base) : l'objet ne peut pas être reconnu. Note `icône absente : <categorie>`.

### 2.2 Calcul du statut
1. On établit la liste des éléments **attendus** (§1.1), sans les facultatifs.
2. **`build_complet`** : tous les éléments attendus valent `found: true`, sans conflit, et tous les `id` existent dans la base.
3. **`build_partiel`** : au moins un élément (même partiel, `counts` > 0) est trouvé, mais pas tous.
4. **`pas_de_build`** : aucun élément trouvé après le tri 4, ou vidéo illisible (supprimée, privée, bloquée), ou écran de composition jamais vu dans la vidéo (note `composition non filmée`). Note : la raison.
5. **Plafonds à `build_partiel`** (même si tout le reste est trouvé), avec la note entre parenthèses :
   - règles du mode inconnues, bloc `null` (`règles <mode> inconnues`). Ombres, successeur et SJW sont alors traités comme facultatifs ;
   - vidéo pas encore passée au tri 4 (`analyse en cours`).
6. **Jamais de `pas_de_build` à cause de l'absence de SJW** quand il n'est pas attendu (règle `sjw: false`).

### 2.3 Confiance et alertes
- `confidence: a_verifier` dans les cas suivants, avec la note entre parenthèses ; le statut n'est pas modifié :
  - élément interdit par les règles mais détecté (`élément interdit détecté : <élément>`) — **seulement si la règle vaut `false`** ; `null` = inconnu, jamais interdit (v5, `data/rules` déduit des écrans, SPEC_ETAPE1 v24 §4.5) ;
  - (v5) POC et GB : deux builds de la même ligne (2 groupes ou 2 équipes) qui ont un chasseur en commun (`chasseur commun aux 2 runs : <id>`) — le jeu l'interdit, c'est donc une erreur de rattachement ou de lecture ; ; **POC depuis la refonte (semaines ≥ 2026-11-19, v11)** : note seulement, jamais `a_verifier` (règle du jeu actuelle non publiée, SPEC_ETAPE1 §9.6)
  - (v5) `element` du build différent de l'élément majoritaire des chasseurs reconnus (`élément de la run incohérent`).
  - chasseur en double dans l'équipe (`doublon : <id>`) ;
  - arme exclusive portée par un autre chasseur que le sien (`weapons.hunter_id` ≠ `id`, `arme d'un autre chasseur`).
- Sinon : `sur`.

## 3. PowerPoint

### 3.1 Fichiers
- **Un PowerPoint par vidéo du top 10 et par langue** (CONTEXTE : un PowerPoint par vidéo ; FR + EN partout) : `exports/<semaine>/builds/<mode>/<rang:02>-<video_id>-fr.pptx` et `…-en.pptx`.
- Une vidéo qui porte 2 runs (POC, GB) donne un seul fichier contenant les 2 builds. Une ligne POC/GB faite de 2 vidéos donne 2 fichiers.
- Généré par `pipeline/export_pptx.py [semaine] [--mode] [--sortie]`, avec python-pptx. Lancé après le calcul des builds, au passage quotidien et au gel. Les fichiers sont réécrits à chaque passage.
- Semaine d'essai (`2026-11-12`) : bandeau rouge `ESSAI — non publié` sur la slide de titre, comme dans l'Excel.

### 3.2 Slides (dans l'ordre)
Pour chaque build du fichier :

| # | Slide | Contenu |
| --- | --- | --- |
| 1 | Titre du build | Mode + nom complet ; semaine ; rang (pastille or/argent/bronze pour 1-3) ; joueur ; score (même format que l'Excel) ; run n/2 et équipe/groupe (POC/GB) ; badge de statut ; lien vers la vidéo à `t_composition` |
| 2 | Sung Jin Woo | 2 armes, 8 pièces d'artefact (grille 4 × 2) + bonus de sets, 3 noyaux, tableau des stats |
| 3-5 | Chasseur 1, 2, 3 (GB : 6 slides, A1 à B3) | Portrait + nom + élément + rôle ; arme ; 8 pièces + bonus de sets ; 3 noyaux ; tableau des stats |
| 8 | Compétences de SJW | Grille 3 + 3 (`sjw.GRILLE_SLIDE`) : compétences en haut, QTE en bas, niveau `+n` |
| 9 | Bénédictions | Grille 4 × 2, niveau `+n` |
| 10 | Soutien de subjugation (POC) | Seulement si trouvé : 3 colonnes, choix sélectionné mis en avant |
| 11 | Statues (v3) | Seulement si trouvé. 5 cartes (grade en grand) ; sous chacune, 3 options : grade + texte. Texte de la base s'il existe, sinon texte lu en italique avec la marque `(JA)` / `(KO)` |
| 12 | Gemmes (v3) | Seulement si trouvé. 5 pastilles de couleur avec niveau ; tableau des bonus totaux (stat, valeur) |

Puis, une seule fois en fin de fichier : **Sources** (voir §3.4).

- Élément « sans objet » (« — » en §1.1) → pas de slide. Élément attendu mais non trouvé → la slide existe avec des cases « Non trouvé ».
- **Nombre de slides par build** (hors slide Sources) :

| Mode | Slides | Détail |
| --- | --- | --- |
| BOT | 9 à 11 | titre + SJW + 3 chasseurs + ombres + successeur + compétences + bénédictions, + statues et gemmes si trouvées |
| POC | 9 à 12 | idem, + subjugation, statues et gemmes si trouvées |
| GB | 12 | titre + SJW + 6 chasseurs + ombres + successeur + compétences + bénédictions, si les règles GB les permettent ([EN ATTENTE]) |

### 3.3 Mise en page (16:9, 13,333 × 7,5 pouces)
- **Charte = celle de l'Excel** : importer les constantes de `export_excel.py`, ne pas les recopier.
  - Fond : `NUIT` 0B0E1A. Panneaux : `PANNEAU` 121830 / `PANNEAU2` 181F3D. En-tête : `ENTETE` 1E1B4B. Texte : `TEXTE` E5E9F5. Texte secondaire : `SOURD` 7F88A8.
  - Couleur du mode : POC EF4444, BOT `BLEU` 38BDF8, GB `OR` F5C542.
  - Statut : complet `VERT`, partiel `AMBRE`, pas de build `ROUGE`. Podium : `OR` / `ARGENT` / `BRONZE`.
  - Police : Segoe UI.
- **Bandeau haut** (0 à 0,9 in) :
  - fond `ENTETE`, liseré de 0,06 in à la couleur du mode ;
  - à gauche, `POC · #1 · <joueur>` (14 pt, `TEXTE`) ; à droite, `Semaine du 12/11/2026` / `Week of 2026-11-12` (12 pt, `SOURD`) ;
  - titre de la slide à 1,0 in : 28 pt, gras, `BLEU`.
- **Contenu** (1,7 à 6,6 in) :
  - icônes en carrés de 1,1 in sur panneau arrondi, nom sous l'icône (12 pt, 2 lignes au plus) ;
  - niveaux en pastille (`+5`, `Lv 25`) ;
  - tableau des stats en 2 colonnes (stats | attributs), valeurs comme à l'écran (`50 % (19 191)`).
- **Pied** (6,9 à 7,5 in) :
  - à gauche, la source (11 pt, `SOURD`) : `Vidéo : <chaîne> — youtu.be/<id>?t=<t>` ;
  - à droite : `Shadow Ledger · shadowledgerhq.github.io · @shadowledger_hq`.
- **Cases d'état** (bordure pointillée `SOURD`) :
  - « Non trouvé dans la vidéo » / « Not found in the video » ;
  - « Non géré pour l'instant » / « Not supported yet » (éléments [EN ATTENTE]) ;
  - « Icône inconnue » / « Unknown icon » (`unmatched`).
- **Noms** : `name.fr` dans le fichier FR, `name.en` dans le fichier EN.
  - Si `name.fr` est vide, on affiche `name.en` en italique avec la marque `(EN)`. Si les deux sont vides, on affiche l'`id` en italique.
  - Jamais de traduction faite par le code ou par Claude.
- **Libellés fixes** (titres de slides, cases, pied) : dictionnaire FR/EN dans `config.libelles`. Exemples : « Ombres / Shadows », « Successeur / Successor », « Bénédictions / Blessings », « Compétences de Sung Jin Woo / Sung Jin Woo's Skills », « Noyaux / Cores », « Artefacts / Artifacts ».
- **Visuels** : seulement les icônes de `data/icons/` (crédits dans `CREDITS.md`) et des formes simples. Aucune capture de joueur, aucun visuel officiel hors fan kit.
- **Notes de l'orateur** de chaque slide, en FR dans les deux fichiers (usage interne) : horodatages `t`, scores de correspondance, `unmatched`, notes du build.

### 3.4 Slide « Sources » (dernière slide)
- Vidéo : titre, chaîne, lien, date de publication, horodatages utilisés.
- Données du jeu : `data/db` (Shadow Ledger), sources de la base : slagate.com (autorisation de Sohoven), wiki Fandom (CC BY-SA), forum Netmarble ; version du jeu (`patches.json`, dernière version).
- Crédits des icônes : contenu de `data/icons/CREDITS.md`, résumé.
- Champ `spec` : numéro de version de cette spec appliqué par le code (lu dans `config.spec_version`, pas écrit en dur).
- Mention : « Build relevé automatiquement à partir de la vidéo ; éléments non trouvés signalés. » / « Build read automatically from the video; missing elements are flagged. »
- Date de génération, `spec` = 5 (le code écrit encore 3 : `builds.py`, à aligner).

## 4. Origine des données

| Donnée | Source | Qui la remplit |
| --- | --- | --- |
| Top 10, `video_id`, `t`, équipe/groupe | `data/runs/` (étape 1) | Pipeline étape 1 (discussions 1 et 8) |
| Éléments autorisés par mode et par semaine | `data/rules/<semaine>.json` | Alexis via la discussion 2 (POC, BOT) et la discussion 1 |
| Identité des objets du build (persos, armes, pièces, noyaux, ombres, successeur, compétences, bénédictions, subjugation, handicaps) | Images de la vidéo (tris 2 à 4, écran de composition), comparées à la banque d'icônes | Pipeline étape 2 (discussion 8) |
| Niveaux, stats, grades des statues, niveaux et bonus des gemmes | OCR des chiffres et lettres sur les images | Pipeline étape 2 (discussion 8) |
| Noms écrits (armes, personnages) | OCR, comparés aux noms de la base | Pipeline étape 2 (discussion 8) ; noms JA/KO : discussion 9 |
| Noms FR/EN/KO, rareté, élément, rôle, effets, paliers de set, coûts des handicaps | `data/db/*.json` (slagate.com, routes GET publiques autorisées ; wiki Fandom ; forum Netmarble) | Discussion 9 (Base de données) |
| Icônes | `data/icons/` | Discussion 9 |
| Bonus de sets actifs | Calculés | Pipeline étape 2 |
| Mise en page, libellés FR/EN | Cette spec + `config.libelles` | Discussion 8 |
| Contrôle des builds produits | Checklist du skill + §6 | Discussion 2 |

**Aucun relevé manuel (v5, demande d'Alexis du 15/11)** : tout élément vient du pipeline ou de la base ; un élément non lu reste `null` / « Non trouvé », jamais complété à la main. L'ordre des compétences en combat n'est pas dans le build : il vient du relevé automatique de rotation (`data/rotations/`, discussion 3 et 8), qui réutilise l'identification des chasseurs de l'étape 2 (cartes de référence).

Le tri 1 (texte) **ne remplit aucun élément** en v1 : une description qui liste un build n'est pas vérifiable à l'image. On la garde dans `notes` comme indice.

## 5. [EN ATTENTE] — à coder en « non géré » propre

Réglés et retirés de ce tableau : stats facultatives (`stats_obligatoires = false`, l'écran n'apparaît que si le joueur l'ouvre), compétences des chasseurs hors build (« plus tard »), statues et gemmes valables dans tous les modes. Les numéros restants gardent leur numérotation d'origine.

| # | Manque | Ce que le code fait en attendant | Qui débloque |
| --- | --- | --- | --- |
| 1 | **Zones des onglets** : BOT et POC (5 onglets, v10) calibrés ; GB, POC subjugation à calibrer | Zones absentes → note `zones <mode>/<onglet> non définies` | Le pipeline enregistre les images de composition extraites des vidéos du top 10 dans `docs/essais/composition/auto/<mode>/<video_id>_<onglet>_<t>.png` (1 par onglet, meilleure résolution) ; la discussion 2 y définit les zones, la discussion 8 les code. Aucune capture demandée à Alexis. |
| 2 | **Seuils et masques par catégorie** | `seuil_icone.<categorie>` 0,55, `seuil_sur` +0,10, `ecart_icone` 0,05, `masques` [À CONFIRMER] | Essai sur les captures BOT puis 3 vidéos ; résultats à la discussion 2 |
| 3 | **Règles POC et GB** (`modes.poc` et `modes.gb` à `null`) | SJW, ombres, successeur traités comme facultatifs ; statut plafonné `build_partiel`, note `règles <mode> inconnues` | Alexis |
| 4 | **Écrans de composition GB** (Team A/B, 6 chasseurs, SJW ?) : non décrits | Mode `gb` reconnu, aucun élément cherché, note `composition GB non décrite`, `pas_de_build` | Images extraites des vidéos GB du classement (`auto/gb/`, ci-dessus), puis discussion 2 |
| 5 | **Icônes absentes de la banque** (196 `icon: null` au 14/11, surtout armes ; **pas de dossier `successors/`**) | L'objet ne peut pas être reconnu : `unmatched`, note `icône absente : <categorie>` | Discussion 9 (demande envoyée par la discussion 2) |
| 8 | **Stats des pièces d'artefact, sens des pastilles `1`/`2` au-dessus des colonnes d'artefacts** | Non lues | Captures + discussion 2 |
| 9 | **Libellés et onglets des clients autres que KR/JP** (EN, PT…) pour reconnaître l'écran de composition | Reconnaissance par la disposition (icônes) et non par le texte ; si impossible, note `composition <langue> non reconnue` | Captures |
| 10 | **Niveaux** (arme `+100`, étoiles, niveau du successeur) | `level: null` si non lu ; jamais requis pour le statut | — |
| 11 | **Logo Shadow Ledger** | Mot « SHADOW LEDGER » en texte (Segoe UI, gras, `BLEU`) | Discussion 4 |
| 12 | **Noms FR manquants** (170 au 14/11) | Nom EN en italique + `(EN)` | Discussion 9 |
| 13 | **Ombres 02 et 03** : seule une bande de l'illustration est visible | Comparer la bande à la zone correspondante de l'icône ; sous le seuil → `unmatched` | Essai |
| 14 | **Type des compétences de SJW** (skill / ultimate / QTE) dans `sjw_skills.json` (champ `type` vide) | Candidats = toutes les compétences de SJW | Discussion 9 |
| 15 | **Noms JA et KO dans la base** (chasseurs, armes, successeurs, ombres) pour la reconnaissance par le nom | Comparaison avec les noms présents seulement (EN/FR) ; sans nom JA/KO, le nom lu reste `unmatched` | Discussion 9 |
| 16 | **Statues** : catégorie absente de la base (options, grades, effets) | Grades lus, texte lu gardé tel quel, `id: null` | Discussion 9 (catégorie `statues`) + captures |
| 17 | **Gemmes** : noms des 5 couleurs et effets | `color: null`, niveaux et bonus lus | Discussion 9 (catégorie `gems`) |

## 6. Contrôles (discussion 2)

À chaque passage, le rapport `data/builds/<semaine>/_rapport.md` donne, par mode :
- le nombre de builds par statut ;
- la liste des `a_verifier` ;
- les `unmatched` par catégorie ;
- les éléments interdits détectés ;
- les `id` introuvables (erreur) ;
- les fichiers PowerPoint produits.

Checklist de la discussion 2 :
- [ ] Un build par run du top 10 (×2 runs pour POC et GB) ou la raison de l'absence.
- [ ] Chaque `id` existe dans la base.
- [ ] `status` cohérent avec `found` et les plafonds (§2.2).
- [ ] Aucun élément interdit par les règles.
- [ ] Un PowerPoint par vidéo et par langue ; nombre de slides conforme au §3.2.
- [ ] Noms FR/EN conformes (aucun nom inventé).

## 7. Tests demandés

1. (retiré v11 : HOTM arrêté)
2. (retiré v11 : HOTM arrêté)
3. (retiré v11 : HOTM arrêté)
4. (retiré v11 : HOTM arrêté)
5. POC avec règles `null` et tout trouvé → `build_partiel` (`règles poc inconnues`).
6. Aucun élément → `pas_de_build` avec raison.
7. Vidéo à 2 runs → 1 fichier, 2 builds, slide Sources unique.
8. `name.fr` vide → nom EN en italique + `(EN)` dans le fichier FR.
9. Élément `unmatched` → case « Icône inconnue », non compté.
10. (v2) Build BOT sans aucune stat, tout le reste trouvé → `build_complet`.
11. (v2) Captures BOT `docs/essais/composition/` : noyaux des 4 personnages reconnus ; positions des 8 pièces conformes au tableau du §1.3 ; 6 compétences de SJW rattachées aux bons emplacements (`qte_1` sans niveau).
12. (v2) Score entre le seuil et `seuil_sur` → élément gardé, `confidence: a_verifier`, note `reconnaissance faible`.
13. (retiré v11 : HOTM arrêté)
14. (v3) `poc_stats_chasseur_1_ja.png` : écran `stats` reconnu, nom `クリストファー・リード` lu, 10 stats lues (`accuracy` = 88.32 % / 28905, `cooldown-reduction` = 0 % / 0), rattachées au bon chasseur si `name.ja` existe, sinon `unmatched` + stats gardées sous `unmatched`.
15. (v3) `poc_sjw_ja.png` : fiche de SJW reconnue ; 6 compétences rattachées par leur libellé ; attributs `strength` 19, `vitality` 10, `agility` 10, `intelligence` 1335, `perception` 10 ; 2 noms d'armes lus.
16. (v3) Build sans statues ni gemmes → aucune slide 11-12, statut inchangé.
17. (v3) Nom et icône en désaccord → `confidence: a_verifier`.
18. (v4) Semaine 2026-11-12, BOT sans ligne classée → builds pour les 9 lignes `a_verifier` (wJ9CwjKwyco en `provisional_rank` 1), `line_provisional: true`, bandeau dans le PowerPoint. GB (lignes classées) inchangé.
19. (v5) Carte de référence et icône en désaccord → la carte l'emporte, note. Aucune carte ni nom → `unmatched`.
20. (v5) Règle `null` + élément vu → pas d'alerte « interdit » ; règle `false` + élément vu → `a_verifier`.
21. (v5) Deux runs GB d'une même ligne avec un chasseur commun → `a_verifier` sur les deux builds.
22. (v5) `element` repris de `runs_detail[i].element` (`null` si absent).
23. (v10) Images auto POC (`auto/poc/`) : chaque zone de `zones.poc` recadre l'objet attendu (pas de case vide) ; `equipe.label` lit 1 sur zFsAGI_xyOQ (`1팀`) et sur 2AJljDc_nN4 artefacts/compétences (`Team 1`), 2 sur 2AJljDc_nN4 noyaux (`Team 2`).
24. (v10) Run POC `team: 1` avec des images d'onglet en équipe 1 et en équipe 2 → seules les images équipe 1 sont lues ; note absente.
25. (v12) Crops `_crops/poc-2026-11-12-zFsAGI_xyOQ-1_sjw_skills_*` : au moins 3 compétences sur 6 reconnues ou laissées `null` sans fausse reconnaissance (contrôle par la discussion 2 sur la PowerPoint).
26. (v12) Vidéo sans composition détectée → 5 images dans `auto/<mode>/_non_vu/`.
27. (v13) `poc_competences_ja.png` : aucune reconnaissance d'un élément différent de la pastille ; `skill_2` ≠ rune--cold-ice, `qte_3` ≠ qte--frappe-de-glace ; zéro fausse reconnaissance (un `null` est accepté).
28. (v16, remplace v14) Tuiles de `verites_sjw_skills.json` : ≥ 80 % reconnues, les 3 « forte » reconnues, zéro fausse ; `poc_competences_ja.png` `skill_2` → `null` ou une icône de la famille à traits.
29. (v18, remplace v15) Build où tout est trouvé sauf `skill_1` et `skill_2` (`null`) → `build_complet`, note `compétences de SJW non lues (méthode en cours)` ; `ultimate` non lu → `build_partiel`.
