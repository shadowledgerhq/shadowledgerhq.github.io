# SUIVI — 2 Builds — 2026-11-29
## Fait
- SPEC_ETAPE2 v18 codée : compétences SJW par emplacement (ultime + QTE comptés, skill_1/skill_2 facultatifs) ; méthode famille de glyphe + élément (12/14 vérités, 0 fausse)
- v12-v17 codées : glyphe SJW, pastille d'élément obligatoire, bandeau 편성 고정 (masque), diagnostic `_non_vu`, images GB `auto/gb/`, `blancs_max` noyaux BOT ; vérités `docs/essais/builds/verites_sjw_skills.json` (14 tuiles)
- Contrôle builds 2026-11-12 (25 builds : 0 complet, 10 partiels, 15 sans build) → docs/essais/builds/controle-2026-11-12.md
- v11 : HOTM retiré ; POC refonte : chasseur commun = note, top 10 POC palier / Goal Progress / Rank Score
- v10 : zones POC 5 onglets validées, zone numéro d'équipe, images d'une seule équipe par build, fondus écartés
## En cours
- Attente de la relance PC des builds 2026-11-12 (prend v12 à v18)
## À faire
- Après relance : recontrôler les builds 12/11 ; trancher les « composition non filmée » (auto/<mode>/_non_vu/) ; lire `blancs_max` (noyaux BOT) ; vérifier la lecture de l'équipe POC (test 23) et les fondus écartés
- Zones GB depuis auto/gb/ (6 chasseurs, équipes A et B)
- Vérités skill_1/skill_2 (≥ 10 tuiles : étoile-kick, traits, orbite, tourbillon) depuis les images auto
- Builds POC 19/11 (refonte) : 2 builds par ligne, un par équipe, à contrôler au premier passage
- Note `formation imposée` par OCR : encore à coder (Code)
- Zones POC subjugation : dès qu'une image existe ; recaler min_corr_remanentes sur des vidéos 1080p
## Besoin d'Alexis
- Relancer les builds sur le PC : py -3 pipeline\pc.py builds --semaine 2026-11-12
## Demandes de modif du skill
- rien
