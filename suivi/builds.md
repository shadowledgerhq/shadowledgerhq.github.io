# SUIVI — 2 Builds — 2026-11-29
## Fait
- v17 codée (12/14, 0 fausse) ; SPEC_ETAPE2 v18 : ultime + QTE comptés, skill_1/skill_2 facultatifs
- Banque des compétences SJW confirmée juste (ultimes) ; SPEC_ETAPE2 v17 : méthode famille de glyphe + élément
- Vérités terrain compétences SJW (14 tuiles) + SPEC_ETAPE2 v16 (test 28 corrigé : skill_1 JA = deaths-dance--wildfire)
- v14 : comparaison par masques ne distingue pas les compétences SJW → SPEC_ETAPE2 v15 : sjw_skills facultatif, vérités terrain à fournir
- Contrôle v13 : zéro fausse reconnaissance, mais candidats skill_1/skill_2 croisés → SPEC_ETAPE2 v14 ; qte_1 = foulée de l'ombre juste
- Contrôle v12 : 3 reconnaissances de compétences SJW fausses → SPEC_ETAPE2 v13 (pastille d'élément obligatoire, glyphes dorés, inversion skill_1/skill_2)
- Contrôle builds 2026-11-12 (25 builds : 0 complet, 10 partiels, 15 sans build) → docs/essais/builds/controle-2026-11-12.md ; SPEC_ETAPE2 v12 (glyphe SJW, bandeau 편성 고정, noyaux BOT, diagnostic non filmé, images GB)
- SPEC_ETAPE2 v11 : HOTM retiré (décision d'Alexis 28/11) ; POC refonte : chasseur commun = note seulement ; top 10 POC dans l'ordre palier / Goal Progress / Rank Score
- SPEC_ETAPE2 v10 : zones POC 5 onglets validées (aucune retouche) sur auto/poc 1920×1080 EN+KR ; zone numéro d'équipe ; images d'une seule équipe par build ; image de fondu écartée
- v9 : ligne classée garde toujours son build ; v8 (top 10 mixte, champ spec) codée par Code
## En cours
- Code : coder v18 (statut par emplacement), puis relance PC des builds 2026-11-12
## À faire
- Vérités skill_1/skill_2 (≥ 10 tuiles : étoile-kick, traits, orbite, tourbillon) avec les images auto des prochains passages
- Prochain passage PC : lire `blancs_max` (noyaux BOT) dans les traces ; vérifier la lecture de l'équipe (1팀 / Team 1 / Team 2, test 23) et les images écartées pour fondu
- Après v12 : recontrôler les builds 12/11 ; trancher les 6 « composition non filmée » (auto/<mode>/_non_vu/) ; zones GB depuis auto/gb/
- Builds POC 19/11 (refonte) : 2 builds par ligne, un par équipe, à contrôler au premier passage
- Zones POC subjugation : dès qu'une image existe
- Recaler min_corr_remanentes sur des vidéos 1080p
## Besoin d'Alexis
- Relancer les builds sur le PC (v15 codée : possible dès maintenant) (py -3 pipeline\pc.py builds --semaine 2026-11-12)
## Demandes de modif du skill
- rien
