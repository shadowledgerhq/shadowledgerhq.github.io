# GABARIT — vidéos de guide Shadow Ledger — v4 (2026-12-02 : format des clips verticaux, `anti-ai-writing`) ; v3 (2026-11-28 : scène `team`) ; v2 (2026-11-28 : gabarits POC et GB)

Demandeur : discussion 3 (Theorycraft & vidéos). Code : discussion 8. Vidéos 100 % schémas (CONTEXTE §4, étape 3b) : aucune image de tiers, tout est dessiné.

## 1. Fichiers par vidéo : `videos/<semaine>/<mode>/`
| Fichier | Rôle |
| --- | --- |
| `video.json` | **Source unique** : scènes, durées, texte FR/EN, storyboard, sources, estimations. Écrit par la discussion 3. |
| `script.md` | Généré depuis `video.json` (`pipeline/video/script_md.py`) : minutage, storyboard, narration FR/EN côte à côte. Jamais modifié à la main. |
| `<mode>-<semaine>-<fr|en>[-vertical].mp4` | Rendu (`pipeline/video/rendu.py`). **Pas dans le dépôt** (poids) : gardé sur le PC ; envoi YouTube en « Privé » seulement avant le lancement. |

Modes : `poc`, `bot`, `gb` (HOTM arrêté le 28/11/2026, décision d'Alexis : plus de vidéo HOTM).

**Clip vertical** (TikTok, Shorts, Reels ; `--vertical`) : 1080 × 1920, **61 à 180 s** (`docs/reseaux/RESEAUX.md` §4.1), scènes listées dans `video.json["vertical"]["scenes"]`, outro 3 s. BOT : intro, classement, phases, timeline, points, build, outro. Zone sûre : rien sous y = 1536, à droite de x = 940 ni au-dessus de y = 130 (droite et haut à vérifier au 1er envoi privé) ; titre, bandeau et sources en haut, sous-titres juste au-dessus de la zone du bas. Intro sans son, la voix commence après l'intro.

## 2. Structure type BOT (≈ 75-90 s)
| # | Scène (`type`) | Durée | Contenu |
| --- | --- | --- | --- |
| 1 | `intro` | 2 s | Logo B qui se trace + bandeau du mode (`docs/reseaux/RESEAUX.md` §4) |
| 1b | `titre` | 3-4 s | Mode, boss, semaine (BOT : `S<n>-<w>`), question du guide |
| 2 | `classement` | 8-10 s | Top 5 : joueur, score, origine du score ; « à vérifier » si non confirmé |
| 3 | `phases` (BOT) | 8-10 s | Phases du Results des meilleures runs, où se fait l'écart |
| 4 | `timeline` | 15-25 s | Rotation relevée (`data/rotations/`), une ligne par run du top 3, curseur au rythme du chrono |
| 5 | `points` | 10-15 s | 3-5 repères ; chaque estimation porte l'étiquette ESTIMATION |
| 6 | `build` | 8-12 s | Composition et stuff (`data/builds/`) ; non lu = grisé, jamais complété |
| 7 | `team` (§4.2) | 15-30 s | Meilleure équipe théorique : chaque choix justifié, gain estimé et calcul cité |
| 8 | `points` (limites) | 5-8 s | Ce que la vidéo ne dit pas encore |
| 9 | `outro` | 5 s exactement | Support de l'écran de fin YouTube : logo à gauche, 2 emplacements vides de 420 × 236 px à droite (x 900 et 1380, y 230 ; à vérifier dans l'éditeur YouTube au 1er envoi en « Privé »), comptes et site, crédits des joueurs (RESEAUX.md §4) |

### 2.1 POC (≈ 2-3 min) — refonte du 19/11/2026 (`docs/SPEC_ETAPE1.md` §9)
| # | Scène (`type`) | Durée | Contenu |
| --- | --- | --- | --- |
| 1 | `intro` | 2 s | Bandeau `POC · Semaine du JJ/MM` |
| 2 | `titre` | 3-4 s | Boss / saison POC, palier record de la semaine |
| 3 | `tableau` | 10-12 s | Top 5 dans l'ordre du classement : **palier**, puis **Goal Progress**, puis **Rank Score** ; ex aequo affichés au même rang ; « à vérifier » si non `sûr` |
| 4 | `barres` | 10 s | « Qui fait tomber le boss » : par joueur du top 3, barre 0-100 % des PV du palier = Team 1 % + Team 2 % + reste (contrôle b : Goal Progress = Team 1 + Team 2) |
| 5 | `barres` | 10 s | Contributions d'une équipe : Player (SJW) + Successor + Hunter 1-3 = Total Contribution (si lues ; sinon scène omise). Total Contribution = information, **jamais un critère** |
| 6 | `timeline` | 20-30 s | Une ligne par équipe de la meilleure run (`run_index` 1 et 2), puis 2e joueur |
| 7 | `points` | 10-15 s | Repères (estimations signalées) |
| 8 | `build` | 10-15 s | 2 colonnes : équipe 1, équipe 2 (élément informatif) |
| 9 | `team` (§4.2) | 20-30 s | Deux équipes théoriques sans chasseur commun ; gain estimé en % de PV, calcul cité |
| 10 | `points` (limites) | 5-8 s | |
| 11 | `outro` | 5 s | |

### 2.2 GB (≈ 2-3 min)
| # | Scène (`type`) | Durée | Contenu |
| --- | --- | --- | --- |
| 1 | `intro` | 2 s | Bandeau `GB · Semaine du JJ/MM` |
| 2 | `titre` | 3-4 s | Boss de guilde, attributs variables de la semaine (si lus) |
| 3 | `tableau` | 10-12 s | Top 5 : RC total, RC groupe 1, RC groupe 2, dégâts (départage) ; seules les runs **filmées** (Results) comptent |
| 4 | `barres` | 10 s | RC par groupe pour le top 3 (groupe 1 + groupe 2 = total) |
| 5 | `barres` | 10 s | Final Score d'un groupe = Player's Score + 6 Hunter Rank (si lus ; sinon scène omise) |
| 6 | `timeline` | 20-30 s | Une ligne par groupe (`run_index` 1 et 2) |
| 7 | `points` | 10-15 s | |
| 8 | `build` | 10-15 s | 2 colonnes : groupe 1, groupe 2 (6 chasseurs + SJW chacun) |
| 9 | `team` (§4.2) | 20-30 s | Deux groupes théoriques sans chasseur commun ; RC estimé, calcul cité |
| 10 | `points` (limites) | 5-8 s | |
| 11 | `outro` | 5 s | |

Clip vertical POC et GB (61-180 s) : intro, `tableau`, `barres` (scène 4), `timeline`, `points`, outro 3 s ; + `build` si le clip fait moins de 61 s.

## 3. Règles
- Narration FR et EN passée au skill `anti-ai-writing` avant chaque push (règle du 02/12/2026), puis `script.md` régénéré.
- Narration FR et EN de **même contenu**, au plus ≈ 15 caractères par seconde de scène (lisible en sous-titres, à dire en voix).
- Sans voix : la narration s'affiche en sous-titres. Avec voix (clone d'Alexis) : une piste audio par langue, les sous-titres restent en option.
- Toute donnée non observée = estimation, signalée à l'écran (étiquette ESTIMATION, marqueur creux sur la timeline).
- Chaque scène cite ses sources (fichiers du dépôt, base de données).
- Avant le lancement : bandeau « ESSAI INTERNE · DONNÉES PROVISOIRES » sur chaque scène, données provisoires marquées « à vérifier ».
- Crédits : chaîne YouTube de chaque run utilisée, en outro (et en description de la vidéo).
- Charte (RESEAUX.md §1) : fond `#0B0D17`, violet `#7C5CFF` (SJW), bleu glace `#4FD1FF` (chasseur), texte `#EDEBFF`, police Inter ; en plus pour les schémas : ambre (changement de chasseur), vert (confirmé), rouge (à vérifier). Logo : `logo-b-sceau.svg` (champ `logo` de `video.json`).
- 1920×1080, 30 i/s, H.264 ; piste audio muette tant qu'il n'y a pas de voix.

## 4. Format de `video.json`
```json
{"gabarit": 1, "week": "2026-11-12", "mode": "bot", "boss": "Baruka", "season_week": "S20-4",
 "status": "essai-interne | final",
 "badge": {"fr": "...", "en": "..."}, "logo": "docs/reseaux/logo-b-sceau.svg", "size": [1920, 1080], "fps": 30,
 "scenes": [{"id": "", "type": "intro | titre | classement | phases | tableau | barres | timeline | points | build | team | outro",
   "duration": 0, "title": {"fr": "", "en": ""},
   "narration": [{"t": 0.3, "fr": "", "en": ""}],
   "storyboard": "", "sources": [], "estimates": []}]}
```
Champs propres à chaque type : voir `videos/2026-11-12/bot/video.json` (exemple complet). `timeline.rows[].file` pointe vers le relevé de rotation ; un `t_game` absent est interpolé sur `t_run` et dessiné creux (estimation).

### 4.1 Types génériques (v2, pour POC et GB ; BOT peut les utiliser aussi)
- **`tableau`** : `columns: [{"key": "", "head": {"fr": "", "en": ""}, "fmt": "texte | entier | pct | chrono | rank_score | rc | degats", "accent": false}]`, `rows: [{"rang": 1, "<key>": valeur, "etat": "sur | a_verifier", "note": {"fr": "", "en": ""}}]`, `footnote`. Rang identique = ex aequo. Formats : `pct` 2 décimales + « % » ; `rank_score` et `entier` avec séparateurs (espace fine en FR, virgule en EN) ; `degats` abrégé (T, B) avec « ≈ » si `exact: false` ; `rc` = « 332 RC ».
- **`barres`** : `axis_max` (100 pour des %, sinon la plus grande somme), `unit`, `rows: [{"label": "", "sub": {"fr": "", "en": ""}, "segments": [{"value": 0, "label": {"fr": "", "en": ""}, "color": "sjw | hun | tag | ok | muted | warn", "est": false}], "total": {"fr": "", "en": ""}}]`. Segments empilés de gauche à droite, valeur écrite dans le segment s'il est assez large ; `est: true` = hachuré + étiquette ESTIMATION ; animation : croissance de gauche à droite, une ligne après l'autre.
- **`timeline`** : `rows[].run_index` (défaut : dernière run du fichier) choisit l'entrée de `runs[]` (POC : équipe ; GB : groupe).
- **`build`** : nombre de colonnes libre (POC/GB : 2).

Exemples à données **fictives** (pour tester le rendu, jamais publiés) : `videos/_exemples/poc/video.json`, `videos/_exemples/gb/video.json`.

### 4.2 Type `team` (v3) : meilleure équipe théorique
```json
{"type": "team", "base_run": "bot-2026-11-12-<video_id>",
 "columns": [{"head": {"fr": "Équipe", "en": "Team"}, "element": null,
   "slots": [{"role": "sjw | hunter | shadow | successor", "id": "<id de la base>",
     "weapon": "<id>", "set": "<id>", "core": "<id>",
     "etat": "observe | choix", "seen_in": ["<run_id>"],
     "why": {"fr": "", "en": ""}, "source": "data/db/... | slagate.com/..."}]}],
 "rotation": {"fr": "", "en": ""},
 "gain": {"base": 0, "estime": 0, "unit": "seconds | pct | rc", "calcul": {"fr": "", "en": ""}, "sources": []}}
```
- Colonnes : BOT 1 ; POC 2 (équipes) ; GB 2 (groupes A + B, 6 chasseurs + SJW chacun). POC et GB : aucun chasseur commun entre colonnes (règle du jeu à vérifier pour POC depuis la refonte du 19/11 : par prudence, jamais de commun).
- `etat` : `observe` = vu dans une run du top (`seen_in` obligatoire, bordure verte) ; `choix` = remplacement théorique (bordure violette pointillée + étiquette THÉORIQUE). Tout `choix` a un `why` et une `source`.
- Élément interdit (`data/rules/<semaine>.json` = `false`) : jamais proposé ; `null` = inconnu, signalé « à vérifier ».
- `gain` : toujours une **estimation** (étiquette ESTIMATION), affiché en 2 barres (base observée / estimée) ; `calcul` = formule en une ligne avec ses valeurs ; sans calcul sourcé, `gain` = `null` et la barre estimée n'est pas dessinée.
- Animation : une case après l'autre (≈ 1 s chacune), puis la barre de gain. Horizontal : colonnes côte à côte, `why` sous chaque case (2 lignes max). Vertical : colonnes empilées, `why` replié sur 830 px, zone sûre §1.
- Exemple à données fictives : `videos/_exemples/bot/team.json`.

## 5. Clips verticaux : format des créateurs (v4, 02/12/2026)
Règle de Prompt (CONTEXTE §4, étape 4), détail côté Réseaux : `docs/reseaux/RESEAUX.md` §4.1 « Format ». S'applique au rendu `--vertical` seulement ; le format horizontal ne change pas.
- **Ouverture `liste`** (0-3 s, remplace l'intro en vertical) : la liste numérotée est annoncée dès la 1re seconde. Champs : `title` au format de RESEAUX.md (« Top 5 BOT · 4 points clés » / « Top 5 BOT · 4 key points », nombres = éléments réellement montrés), `items: [{"n": 1, "fr": "", "en": ""}]` (3 à 5 lignes courtes), `vertical_only: true` (scène ignorée en horizontal). Logo petit en haut (y ≥ 130), titre en gros, les lignes apparaissent une par une (≈ 0,4 s chacune).
- **Rythme** : un changement de plan toutes les **2 à 4 s**. En vertical, une scène de plus de 4 s est découpée par le rendu en plans de 2 à 4 s : révélation d'une ligne, d'une barre ou d'un point par plan, ou zoom sur l'élément commenté (`narration[].focus` = index de la ligne, facultatif) ; `timeline` : un plan par marqueur ou fin de phase. Aucune image fixe plus de 4 s. Coupe franche entre deux plans, pas de fondu.
- **Mot-clé** : `narration[].kw = {"fr": "", "en": ""}` (1 à 3 mots, ex. « 0,3 s », « Phase 2 ») affiché en gros (≈ 96 px, gras, centré, juste au-dessus des sous-titres, sous y = 1536) pendant la ligne de narration. Sans `kw`, rien.
- **Appel à l'action** : l'outro verticale (3 s) affiche `cta = {"fr": "Suis le classement chaque semaine", "en": "Follow for weekly rankings"}` (texte de RESEAUX.md ; la 2e moitié, « Classement complet sur le site », est déjà dans la ligne du site de l'outro) puis le site. « Commente X et je t'envoie… » : seulement après le lancement (outil d'envoi à choisir).
- Exemple de test (copie de la vidéo BOT 2026-11-26 avec `liste`, `kw` et `cta`) : `videos/_exemples/bot/vertical_v4.json`. Reporté dans `videos/2026-11-26/bot/video.json` le 03/12.


## 6. Critères « vidéo sûre » (avant toute publication, décision d'Alexis du 03/12/2026)

Rien n'est publié tant qu'Alexis n'a pas donné son feu vert (CONTEXTE §2). Une vidéo n'est proposée à Alexis comme publiable que si **tous** les points sont remplis :

1. **Classement** : chaque chrono / score affiché est `confidence: sur` (confirmé sur l'écran Results ou de palier) ; aucun badge « à vérifier », aucun millième manquant (`19.5xx`), aucune semaine douteuse.
2. **Semaine en cours** : données de la semaine annoncée (pas une reprise d'une semaine passée, sauf vidéo explicitement « retour sur »).
3. **Chasseurs identifiés** sur les rotations montrées (aucun « inconnu » / « non identifié »).
4. **Builds du top 3 relus** (discussion 2) ; aucun champ « non lu » dans la scène `build`.
5. **Équipe théorique** (scène `team`) présente, chaque choix sourcé (slagate.com d'abord) ; gain affiché seulement avec son calcul.
6. **Estimations** : chacune signalée à l'écran ET justifiée ; aucune donnée de jeu sans source datée.
7. **Bandeau** : `status` passe de `essai-interne` à `publiable` (le bandeau « ESSAI INTERNE » disparaît) seulement quand 1 à 6 sont remplis.
8. **Rendu** : mp4 FR et EN contrôlés image par image (2 i/s) : zone sûre verticale (y 130-1536, x ≤ 940), aucun texte superposé ou coupé, noms CJK lisibles.
9. **Voix** FR et EN (échantillon d'Alexis, CONTEXTE §9) et piste son ; sinon sous-titres seuls, à valider par Alexis.
10. **Relecture** : narration passée à `anti-ai-writing` ; Alexis a vu la vidéo.

## 7. Partie theorycraft (v5, 03/12/2026, demande d'Alexis : « très poussée »)

Chaque vidéo de mode a deux parties : **analyse** (ce que montrent les runs) puis **theorycraft** (pourquoi ça marche et comment faire mieux). La partie theorycraft s'appuie sur un dossier `videos/<semaine>/<mode>/theorycraft.md` (justification complète, sources, observé / déduit / théorique), dont les scènes sont le résumé.

Scènes (ids `tc_*`, après `build`, avant `limites`) :
1. `tc_titre` (`titre`, 4 s) : carton de section.
2. `tc_convergence` (`tableau`, ≈ 14 s) : ce que tout le top joue pareil (sets, ombres, rémanent, QTE), avec le compte « n runs / n lues ».
3. `tc_team` (`team`, ≈ 24 s) : équipe théorique compte max ; chasseur déduit du set = `observe` + « déduit, à vérifier » dans `why` et dans `estimates` ; remplacement = `choix`.
4. `tc_buffs` (`barres`, `unit: "s"`, ≈ 14 s) : durées des buffs de l'équipe face à la durée du combat (BOT) ; POC/GB : fenêtres de buffs face aux phases ou aux délais de recharge.
5. `tc_pistes` (`points`, ≈ 14 s) : 3 à 5 pistes concrètes ; toute piste non vérifiée en run = `estimates`.
Vertical : `tc_team` et `tc_buffs` (+ ligne « L'équipe théorique » dans la `liste`).

Règles : chaque valeur de jeu vient de `data/db/` ou de slagate.com (page et date) ; un chasseur n'est « identifié » que s'il est lu à l'écran, sinon « déduit » ; pas de gain chiffré sans formule sourcée (`gain: null`). Méthode de déduction : le set 8 pièces désigne la classe qui l'active (Briseur, Accumulateur, Soutien…), recoupé avec l'élément et la page slagate du chasseur.
