@echo off
rem Une seule fois par PC : verifie Python, installe les dependances, donne son nom a ce PC (perso / lycee / boulot), cree la tache planifiee, teste GitHub.
cd /d "%~dp0.."
echo === Shadow Ledger : installation de ce PC dans le reseau de 3 PC ===
where git >nul 2>nul
if errorlevel 1 (
  echo ERREUR : Git n'est pas installe. Tape : winget install Git.Git   puis ferme cette fenetre et relance ce fichier.
  goto fin
)
py -3 --version >nul 2>nul
if errorlevel 1 (
  echo ERREUR : Python n'est pas installe. Tape : winget install Python.Python.3.12   puis ferme cette fenetre, rouvre-la et relance ce fichier.
  goto fin
)
echo [1/4] Mise a jour du code...
git checkout -- data
git pull origin main
if errorlevel 1 goto erreur
echo [2/4] Installation des modules Python (quelques minutes la premiere fois)...
py -3 -m pip install --upgrade pip
py -3 -m pip install -r requirements-pc.txt
if errorlevel 1 (
  echo ERREUR pendant l'installation des modules Python : copie tout ce texte a Claude.
  goto fin
)
where tesseract >nul 2>nul
if errorlevel 1 echo ATTENTION : Tesseract (lecture des images) est introuvable. Tape : winget install UB-Mannheim.TesseractOCR  (cocher Korean et Japanese), puis ajoute C:\Program Files\Tesseract-OCR au PATH.
where ffmpeg >nul 2>nul
if errorlevel 1 echo ATTENTION : ffmpeg est introuvable. Tape : winget install Gyan.FFmpeg
echo [3/4] Nom et role de ce PC...
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\installer_reseau.ps1"
if errorlevel 1 goto erreur
echo [4/4] Test de la liaison avec GitHub...
py -3 pipeline\pc.py reseau
echo.
echo Si tu vois "Battement envoye a GitHub : OUI" ci-dessus, c'est bon. Sinon copie tout ce texte a Claude.
goto fin
:erreur
echo.
echo ERREUR : copie tout ce texte a Claude. Rien de grave n'a ete casse.
:fin
pause
