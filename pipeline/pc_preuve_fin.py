"""23/12 : jamais de conclusion « écran Results absent » sans preuve.

Échec d'origine : SJGCu1iH6W8 déclarée « sans écran Results » alors qu'il était à la fin de la vidéo. Deux garde-fous :
1. un balayage de toute la vidéo ne compte comme « fait » que s'il est allé au bout (`balayage_fini`) ;
2. tant qu'une vidéo n'a aucune lecture sûre, une planche des dernières secondes est publiée (`planche_fin`) : l'écran se vérifie à l'œil,
   sans retélécharger la vidéo. Aucune lecture n'est tirée de la planche : la barre « sûr » est inchangée."""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "docs" / "essais" / "ocr" / "fin"
DUREE_S, PAS_S, ESSAIS_MAX = 40, 2, 2


def balayage_fini(etat_pc, cle, dans_le_budget):
    """Marque `etat_pc[cle]` seulement si le balayage a fini dans le budget. Coupé : False (la vidéo sera reprise), et au bout de
    `ESSAIS_MAX` coupures le balayage est abandonné mais noté `<cle>_incomplet` (jamais présenté comme complet)."""
    if dans_le_budget:
        etat_pc[cle] = True
        etat_pc.pop(f"{cle}_incomplet", None)
        return True
    etat_pc[f"{cle}_incomplet"] = etat_pc.get(f"{cle}_incomplet", 0) + 1
    if etat_pc[f"{cle}_incomplet"] >= ESSAIS_MAX:
        etat_pc[cle] = True
    return False


def planche_fin(outils, chemin, duree_s, vid, dossier=None, journal=print):
    """Une image JPEG : les `DUREE_S` dernières secondes, une vignette toutes les `PAS_S` s (4 x 5). Retourne le chemin ou None ;
    ne lève jamais (une preuve manquée ne doit pas faire échouer la lecture)."""
    sortie = Path(dossier or DOSSIER) / f"{vid}_fin.jpg"
    try:
        sortie.parent.mkdir(parents=True, exist_ok=True)
        debut = max(0.0, duree_s - DUREE_S)
        outils._lancer([outils.cfg["images"]["ffmpeg"], "-nostdin", "-v", "error", "-y", "-ss", f"{debut:.1f}", "-i", str(chemin),
                        "-vf", f"fps=1/{PAS_S},scale=640:-2,tile=4x5", "-frames:v", "1", "-q:v", "5", str(sortie)], 180)
        return sortie if sortie.exists() else None
    except Exception as e:      # noqa: BLE001
        journal(f"  planche de fin non produite : {str(e)[:80]}")
        return None


def planche_entiere(outils, chemin, duree_s, vid, dossier=None, journal=print):
    """23/12 (WERAD 3a8eTdCS2YY : écran Results ni à la fin ni trouvé) : toute la vidéo en 36 vignettes (6 x 6), pour voir OÙ est
    l'écran. Mêmes garanties que `planche_fin` : ne lève jamais, aucune lecture n'en est tirée."""
    sortie = Path(dossier or DOSSIER) / f"{vid}_entiere.jpg"
    try:
        sortie.parent.mkdir(parents=True, exist_ok=True)
        pas = max(1.0, duree_s / 36)
        outils._lancer([outils.cfg["images"]["ffmpeg"], "-nostdin", "-v", "error", "-y", "-i", str(chemin),
                        "-vf", f"fps=1/{pas:.3f},scale=480:-2,tile=6x6", "-frames:v", "1", "-q:v", "5", str(sortie)], 300)
        return sortie if sortie.exists() else None
    except Exception as e:      # noqa: BLE001
        journal(f"  planche entière non produite : {str(e)[:80]}")
        return None
