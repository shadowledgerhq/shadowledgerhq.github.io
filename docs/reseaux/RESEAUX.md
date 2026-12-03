# Réseaux — kit de lancement (discussion 4)

Version 3 — 2026-12-02 (v3 : textes publics passés au skill anti-ai-writing, format des clips §4.1 ; v1 du 26/11 ; v2 : son de l'intro retiré, emplacements de l'écran de fin, lien Discord ; 27/11 : bannières). **Rien n'est publié ni posé avant le feu vert d'Alexis** (CONTEXTE §2). Ce kit se pose le jour du lancement, dans l'ordre de la section 7.

Limites de caractères : connues au 26/11/2026, **à revérifier** au moment de poser (les plateformes les changent).

## 1. Identité

- Nom affiché : **Shadow Ledger** · identifiant : **@shadowledger_hq** (partout).
- Couleurs : fond `#0B0D17`, violet `#7C5CFF`, bleu glace `#4FD1FF`, texte `#EDEBFF`. Police : Inter (libre, OFL).
- Visuels 100 % originaux : aucun personnage, logo ni capture du jeu (CONTEXTE §4, étape 5).
- Mention « fan project » partout : projet non affilié à Netmarble.

## 2. Logo et photo de profil

Trois pistes (dans `docs/reseaux/` : `logo-a-registre.svg`, `logo-b-sceau.svg`, `logo-c-podium.svg`, aperçu `pistes-logo.png`) :

| Piste | Idée | Lisible à 48 px |
| --- | --- | --- |
| A — Registre | Livre ouvert ; la page droite = barres de classement montantes | moyen (détails fins) |
| B — Sceau | « S » géométrique dans un hexagone dégradé, marque violette = signet du registre | **oui** |
| C — Podium d'ombre | Podium 2-1-3 et son ombre violette, étoile sur le 1er | moyen |

**Choix par défaut : B** pour la photo de profil (seule piste nette en rond de 48 px) ; A ou C réutilisables en bannière. Alexis peut refuser.

Photos de profil (piste B) prêtes dans `profil/` : `profil-youtube-800.png`, `profil-x-400.png`, `profil-instagram-320.png`, `profil-tiktok-200.png`, `profil-discord-512.png` (export `rsvg-convert -w <taille>` ; à refaire si une autre piste est choisie). Bannières (piste B) : `banniere-youtube.svg/.png` (2560 × 1440, texte dans la zone sûre 1546 × 423, vérifié) et `banniere-x.svg/.png` (1500 × 500, texte à droite car la photo de profil recouvre le bas à gauche). À refaire si Alexis choisit une autre piste.

## 3. Descriptions des comptes

**YouTube** (≤ 1 000 car. ; 900 au 28/11)
> FR — Chaque semaine, Shadow Ledger classe les meilleures runs YouTube de Solo Leveling: Arise (Power Of Calamity, Battlefield Of Time, Guild Boss) et en tire un guide par mode, builds du top 10 compris. Pistes audio français et anglais.
> Classements complets et builds : shadowledgerhq.github.io
> Les runs citées sont créditées et liées à leur auteur ; demande de retrait : shadowledgerhq.github.io/site/retrait.html
> Projet de fan, non affilié à Netmarble. Voix de synthèse.
>
> EN — Every week, Shadow Ledger ranks the best Solo Leveling: Arise runs on YouTube (POC, BOT, GB) and turns them into one guide per mode, top 10 builds included. English and French audio tracks.
> Full rankings and builds: shadowledgerhq.github.io
> Runs shown are credited and linked to their creators; removal requests: shadowledgerhq.github.io/site/retrait.html
> Fan project, not affiliated with Netmarble. Synthetic voice.

**X** (≤ 160) : `Classements hebdo Solo Leveling: Arise (POC·BOT·GB) et builds du top 10. Weekly rankings & top 10 builds. FR/EN · fan project` (125)

**Instagram** (≤ 150) : `Weekly Solo Leveling: Arise rankings & top 10 builds 🇬🇧` / `Classements hebdo et builds 🇫🇷` / `Fan project` (98, sur 3 lignes)

**TikTok** (≤ 80, voix EN) : `Weekly Solo Leveling: Arise rankings & builds · FR/EN` (53). Nom affiché : Shadow Ledger (CONTEXTE §9).

**Discord** (description du serveur, ≤ 120) : `Weekly Solo Leveling: Arise rankings & builds. Classements hebdo et builds. FR/EN` (81)

Lien unique dans chaque profil : le site (il renvoie vers tous les comptes).

**Lien d'invitation Discord** : `{{discord_invite}}` — **pas encore créé**. Alexis le crée le jour du lancement (serveur « Shadow Ledger » → Inviter → expiration « Jamais », utilisations illimitées, salon `annonces`) et le colle ici ; le site le reprend dans son pied de page. Avant le lancement, le site garde ce champ vide (aucune invitation publique).

## 4. Intro et outro (≤ 5 s, CONTEXTE §4)

Vidéo 1920 × 1080 et verticale 1080 × 1920, fond `#0B0D17`, sans musique sous licence (son original ou aucun).

**Intro — 2 s**
| t | Image | Son |
| --- | --- | --- |
| 0,0–0,6 s | Le contour hexagonal se trace (dégradé) | aucun |
| 0,6–1,2 s | Le « S » apparaît, signet violet | aucun |
| 1,2–2,0 s | « SHADOW LEDGER » + bandeau du mode (`BOT · Semaine du 26/11`) | aucun |

Son : **aucun** (décision v2 : pas de licence à gérer ; la voix commence après l'intro). Un son original pourra s'ajouter plus tard.

**Outro — 5 s** (exactement 5 s : sert aussi de support à l'écran de fin YouTube, éléments placés sur les 5 dernières secondes)
| t | Image |
| --- | --- |
| 0–5 s | Logo à gauche ; à droite 2 emplacements vides pour l'écran de fin YouTube (vidéo suivante + vidéo du même mode) ; en bas : `@shadowledger_hq` · `shadowledgerhq.github.io` · « Classement complet sur le site / Full ranking on the website » |

Emplacements (1920 × 1080) : 2 cadres de 420 × 236 px à x 900 et x 1380, y 230 (repris du gabarit `docs/GABARIT_VIDEO.md`) : **retenus**. Tailles exactes des éléments YouTube **à vérifier** dans l'éditeur d'écran de fin au 1er envoi en « Privé » ; corriger le gabarit si un élément déborde. Le bouton « S'abonner » de YouTube se place sur le logo, à gauche.

Verticale (TikTok, Shorts, Reels) : outro de 3 s, même texte en haut de l'écran (zone sûre : rien dans les 20 % du bas ni le bord droit).

Génération : script ffmpeg à écrire par la discussion 8 quand la 1re vidéo (discussion 3) sera prête à monter ; texte FR ou EN selon la piste.

### 4.1 Clips verticaux (TikTok, Shorts, Reels) — découpage (28/11)

Rendu automatique : `pipeline/video/rendu.py <video.json> . en <mode>-<semaine>-en-vertical.mp4 --vertical`, scènes lues dans `video.json["vertical"]["scenes"]` (pas de montage à la main). 1080 × 1920, 30 i/s, outro 3 s.

**Durée : 61 à 180 s** (CONTEXTE §4 : TikTok rémunère au-delà de 1 min), cible 65-90 s = somme des `duration` des scènes retenues.

**Ordre** : intro 2 s → résultat d'abord (`classement` / `tableau`) → explication (`phases` / `barres`, `timeline`) → `points` → outro 3 s. Pas de `titre` (le bandeau de l'intro suffit) ni de `limites` (les étiquettes « à vérifier » / « estimation » restent sur chaque scène).
Réglage : < 61 s → ajouter `build`, puis `limites` ; > 180 s → retirer `build`, puis `points`.

| Mode | Scènes du clip | Durée |
| --- | --- | --- |
| BOT | intro, classement, phases, timeline, points, build, outro | 2+9+10+21+13+9+3 = **67 s** (essai 12/11) |
| POC | intro, tableau, barres (scène 4), timeline, points, outro | ≈ 63 s (milieu des fourchettes du GABARIT) ; < 61 s → + `build` |
| GB | intro, tableau, barres (scène 4), timeline, points, outro | ≈ 63 s ; < 61 s → + `build` |

**Zone sûre** : rien d'important dans les 20 % du bas (y > 1536 : légende, boutons), ni à droite de x = 940 (boutons j'aime / partager), ni au-dessus de y = 130 (barre de l'appli). Marges droite et haute [à vérifier au 1er envoi en « Privé »].

**Langue** : piste `en` (texte à l'écran EN). Sous-titres FR (CONTEXTE §4) : fichier .srt tiré des champs FR de `video.json`, à demander à Code quand la voix EN existera ; d'ici là, légende FR/EN.

**Format (CONTEXTE §4, 02/12)** :
- 1re seconde : annonce d'une liste numérotée, en gros texte sur l'intro (`Top 5 BOT · 3 points clés` / `Top 5 BOT · 3 key points`) ; le nombre = celui des éléments réellement montrés.
- Un plan toutes les 2 à 4 s : une scène longue (`timeline` 21 s) change d'image à chaque marqueur ou fin de phase ; aucune image fixe plus de 4 s.
- Mot-clé de chaque plan en gros sous-titre (1 à 3 mots, ex. `Phase 2`, `Top 1`), au-dessus de la zone du bas.
- Fin (outro 3 s) : appel à l'action `Suis le classement chaque semaine · Classement complet sur le site` / `Follow for weekly rankings · Full ranking on the website`.
- « Commente X et je t'envoie… » : **seulement après le lancement**, avec un outil d'envoi automatique de messages privés. Choix par défaut : ManyChat, offre gratuite (Instagram ; TikTok [à vérifier]) ; YouTube n'a pas de messages privés. À poser après 4 semaines de clips.

**Légende** (TikTok ; titre Shorts = ses 100 premiers caractères) :
`BOT S20-4 · Baruka: top 5 & rotation / top 5 et rotation · Full ranking: link in bio / classement complet : lien en bio #SoloLevelingArise #Shorts`
Couverture : image de la scène `classement` / `tableau`. Publication : §6 (samedi et lundi 18h00), rien avant le lancement. Une fiche par clip dans `publication/` (1re : `publication/2026-11-26-bot-vertical.md`).

## 5. Post X du mercredi

**Contenu** : 3 images dans un seul post — POC, BOT, GB (HOTM arrêté définitivement, décision d'Alexis du 28/11/2026). Gabarit : `gabarit-x-mode.svg` (1600 × 900, champs `{{…}}`), aperçu `apercu-post-x.png` (données fictives).

**Données** : seulement les lignes `confidence: sur` avec un `rank` (data/runs/<semaine>/). Moins de 3 lignes sûres → « — » à la place. Nom affiché = nom de la chaîne YouTube (crédit). Unités : POC = « Palier N · X,X % » (palier atteint et Goal Progress, ordre du classement du 28/11, CONTEXTE §3), Rank Score en petit à côté ; BOT = chrono `m:ss.mmm`, GB = RC. Pas de score `a_verifier` dans l'image.

**Texte** (216 car. sur 280 ; URL comptée 23) :
```
🏆 Classement de la semaine · Weekly ranking · Solo Leveling: Arise
Top 3 POC · BOT · GB 👇
Quasi définitif, reset jeudi 01h (Paris) · Final at Thursday reset
Complet / Full: shadowledgerhq.github.io
#SoloLevelingArise
```
Texte alternatif de chaque image (accessibilité) : `<MODE> top 3, semaine du <date> : 1 <chaîne> <score>, 2 …, 3 …`.

Génération des images : `python3 pipeline/post_x.py [semaine]` (Code, 27/11) → `exports/<semaine>/x/` (poc, bot, gb .png + texte.txt + alt.txt ; non versionné). Rangs ex aequo affichés tels quels (1-1-3) ; pied d'image court « Quasi définitif · Near-final » (ou « Classement définitif · Final ranking ») ; noms tronqués à 28 caractères. Contrôlé sur 2026-11-12. Classement sans ligne sûre : pas d'image (retouche demandée à Code). Même image postée dans le salon Discord « classement-de-la-semaine ».

## 6. Calendrier type (après lancement, heure de Paris)

| Jour | Heure | Quoi | Où |
| --- | --- | --- | --- |
| Jeudi | 01h00 | Reset, classement figé | pipeline |
| Vendredi | 18h00 | Vidéo BOT (refaite chaque semaine) | YouTube |
| Samedi | 18h00 | Clip vertical BOT (1-3 min) | TikTok, Shorts, (Reels) |
| Dimanche | 18h00 | Vidéo POC | YouTube |
| Lundi | 18h00 | Clip vertical de la vidéo de dimanche | TikTok, Shorts |
| Mardi | 18h00 | Vidéo GB | YouTube |
| Mercredi | 23h45 | Post X top 3 + Discord | X, Discord |

Lancement : semaines 1 à 4, clips sans « Commente X » ; semaine 5, envoi automatique de messages privés (ManyChat gratuit par défaut, §4.1) si les clips reçoivent des commentaires.

Mercredi 23h45 (Tâche planifiée, 27-28/11) : contrôle à 23h30, post à 23h45 avec l'état du classement à 23h30 ; le passage PC de 23h30 continue après le post, avant le reset de 01h. Contrôle en erreur → post retenu, Alexis prévenu. Heures de vidéo = choix par défaut, à ajuster selon les statistiques après 4 semaines.

## 7. Jour du lancement — ordre de pose

1. Créer le lien d'invitation Discord permanent (section 3) et le mettre dans le site.
2. Photo de profil (piste retenue) sur les 5 comptes.
3. Descriptions (section 3) et lien du site.
4. Discord : salons `annonces`, `classement-de-la-semaine`, `builds`, `discussion-fr`, `discussion-en`, `retrait` (demandes de retrait : preuve = mot « ShadowLedger » dans la description de la chaîne, retrait sous 7 jours, règles de `site/retrait.html`) ; description du serveur.
5. YouTube : bannière, cocher « contenu modifié ou synthétique » sur chaque vidéo, piste audio FR + EN.
6. Premier post X le mercredi suivant le lancement.
7. Semaine 5 : outil d'envoi de messages privés (§4.1), si utile.
