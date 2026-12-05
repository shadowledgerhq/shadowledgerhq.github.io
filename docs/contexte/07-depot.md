# Contexte SLA — 07 Structure du dépôt (§6)

## 6. Structure du dépôt GitHub

```
shadowledgerhq.github.io/
├── data/
│   ├── db/                  base de données du jeu (un JSON par catégorie) + patches.json
│   ├── icons/<categorie>/   banque d'icônes
│   ├── rules/<semaine>.json éléments autorisés par classement, déduits des écrans (true / false / null)
│   ├── runs/<semaine>/      classements publiés : poc.json, gb.json, bot.json (hotm-gate-<n>.json : archive 2026-11-12 seulement)
│   │                        internes : _lectures.json (lectures de score des tris, champ `regles`, entrée de classement.py), _videos.json (titre, chaîne, miniature, durée, mode_guess),
│   │                        _meta.json (fenêtre, gel), _boss.json (boss déduit), _rapport.md (rapport du passage)
│   ├── veille/              veille Netmarble/slagate (netmarble.json, slagate.json, a_traiter.md ; workflow veille-netmarble.yml)
│   ├── pcs/<pc>.json        dernier passage poussé par chaque PC du réseau (docs/GUIDE_3_PC.md, docs/etat_pc.md auto)
│   ├── channels.json        chaînes YouTube suivies (channel_id, nom, playlist d'uploads, ajout manuel ou auto)
│   ├── builds/<semaine>/<mode>/   un JSON par build
│   ├── rotations/<semaine>/<mode>/<video_id>.json   relevé automatique de l'ordre des compétences (+ _crops/)
│   ├── rotations/<semaine>/_rapport.md              rapport du relevé de rotation
│   ├── rejected/<semaine>.json
│   └── processed.json       vidéos déjà traitées ; `pc.sous_titres` et `pc.rotation` = fait | absent | erreur
├── docs/                    spécifications (SPEC_ETAPE1, SPEC_ETAPE2, SPEC_ROTATION, SPEC_SITE…, état actuel), essais, réseaux, contexte/ (sections), CONTEXTE.md (index)
│   └── archives/            historiques des specs, ancienne BOITE.md
├── pipeline/                scripts Python
├── tools/                   scripts ponctuels de la base (parse_fandom_*, apply_*, veille_*)
├── outils-pc/               scripts .bat du PC d'Alexis
├── exports/<semaine>/       Excel et PowerPoint générés
├── videos/<semaine>/<mode>/ scripts FR/EN, storyboard
├── site/                    site statique
├── suivi/                   un SUIVI par discussion, facultatif depuis le 04/12/2026 (anciennes lignes dans suivi/archives/)
└── .github/workflows/       daily.yml (18h), weekly.yml (jeudi 01h), auto-merge-claude.yml, deployer-site.yml (manuel)…
```

Format de `data/rotations/…/<video_id>.json` : voir `docs/SPEC_ROTATION.md` §3 (fait foi ; un objet par run dans `runs[]`, événements horodatés `t` / `t_run`).
