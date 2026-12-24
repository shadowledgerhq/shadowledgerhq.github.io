"""24/12/2026 : les langues de tesseract manquantes s'installent toutes seules au début d'un passage.

Cause racine (pc lycée sans `rus`) : la langue a été ajoutée le 06/12 à `installer_tessdata.ps1`, lancé seulement par `0_demarrer.bat` ;
les passages planifiés et « reparer et lancer » ne le relancent pas, un PC installé avant ne la recevait jamais. Même dossier utilisateur
que le script (sans droits administrateur). Module sans dépendance au reste du pipeline."""
import os
import shutil
import urllib.request
from pathlib import Path

URL = "https://github.com/tesseract-ocr/tessdata_fast/raw/main/{}.traineddata"


def requises(cfg_images):
    """Toutes les langues que la configuration peut demander à tesseract, plus `eng` et `osd`."""
    c = cfg_images or {}
    textes = [c.get("ocr_langues")]
    for cle in ("ocr_langues_mode", "ocr_langues_video", "ocr_langues_chaines"):
        textes += [v for k, v in (c.get(cle) or {}).items() if not k.startswith("_")]
    return sorted({"eng", "osd"} | {l for t in textes if t for l in t.split("+") if l})


def _telecharger(url, dest):
    with urllib.request.urlopen(url, timeout=120) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


def assurer(cfg_images, tesseract, dossier=None, telecharger=_telecharger):
    """Copie ou télécharge les langues absentes dans le dossier utilisateur. Retourne la liste d'alertes (vide si rien à dire).
    Sans `LOCALAPPDATA` (hors Windows) ou sans tesseract : ne fait rien."""
    if dossier is None:
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            return []
        dossier = Path(base) / "ShadowLedger" / "tessdata"
    exe = shutil.which(tesseract or "tesseract") or (tesseract if tesseract and Path(tesseract).exists() else None)
    if not exe:
        return []
    dossier, source = Path(dossier), Path(exe).parent / "tessdata"
    ajoutees, echecs = [], []
    for l in requises(cfg_images):
        dest = dossier / f"{l}.traineddata"
        if dest.exists():
            continue
        try:
            dossier.mkdir(parents=True, exist_ok=True)
            part = dest.with_suffix(".part")
            if (source / dest.name).exists():
                shutil.copy(source / dest.name, part)
            elif l == "osd":                  # facultatif, vient de l'installation
                continue
            else:
                telecharger(URL.format(l), part)
            part.replace(dest)
            ajoutees.append(l)
        except OSError as e:
            echecs.append(f"{l} ({e})")
    alertes = []
    if ajoutees:
        alertes.append(f"langues OCR installées automatiquement : {', '.join(ajoutees)}")
    if echecs:
        alertes.append(f"langues OCR impossibles à installer (nouvel essai au prochain passage) : {', '.join(echecs)}")
    return alertes
