@echo off
rem POINT D'ENTREE UNIQUE, identique sur les 3 PC. Double-clique dessus : il fait tout (et on peut le relancer sans risque).
rem Il se place tout seul dans le dossier du depot (aucun chemin a regler).
cd /d "%~dp0.."
echo ============================================================
echo   Shadow Ledger : demarrage de ce PC
echo ============================================================
echo.
echo [1/6] Programmes necessaires...
where git >nul 2>nul
if errorlevel 1 (
  echo Git manque : installation automatique...
  winget install -e --id Git.Git --accept-package-agreements --accept-source-agreements
  echo.
  echo ==^> Ferme cette fenetre, puis double-clique de nouveau sur 0_demarrer.bat.
  goto fin
)
py -3 --version >nul 2>nul
if errorlevel 1 (
  echo Python manque : installation automatique...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  echo.
  echo ==^> Ferme cette fenetre, puis double-clique de nouveau sur 0_demarrer.bat.
  goto fin
)
echo Git et Python : OK
echo.
echo [2/6] Mise a jour du code depuis GitHub...
git checkout -- data
git pull origin main
if errorlevel 1 goto erreur
echo.
echo [3/6] Modules Python (long la premiere fois, ensuite rapide)...
py -3 -m pip install --quiet --disable-pip-version-check -r requirements-pc.txt
if errorlevel 1 goto erreur
echo OK
echo.
echo [4/6] ffmpeg et Tesseract...
where ffmpeg >nul 2>nul
if errorlevel 1 if not exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe" (
  echo ffmpeg manque : installation automatique...
  winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
)
where tesseract >nul 2>nul
if errorlevel 1 if not exist "%ProgramFiles%\Tesseract-OCR\tesseract.exe" (
  echo Tesseract manque : installation automatique...
  winget install -e --id UB-Mannheim.TesseractOCR --accept-package-agreements --accept-source-agreements
)
set "TESS=tesseract"
if exist "%ProgramFiles%\Tesseract-OCR\tesseract.exe" set "TESS=%ProgramFiles%\Tesseract-OCR\tesseract.exe"
"%TESS%" --list-langs 2>nul | findstr /i "kor" >nul
if errorlevel 1 echo ATTENTION : Tesseract n'a pas le coreen ni le japonais. Relance son installateur et coche Korean et Japanese (voir docs\GUIDE_3_PC.md).
echo.
echo [5/6] Nom et tache planifiee de ce PC...
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\installer_reseau.ps1"
if errorlevel 1 goto erreur
echo.
echo [6/6] Test de la liaison avec GitHub...
py -3 pipeline\pc.py reseau
echo.
echo Si tu vois "Battement envoye a GitHub : OUI" : tout est pret, tu peux fermer.
echo Sinon : copie tout le texte de cette fenetre et envoie-le a Claude.
goto fin
:erreur
echo.
echo PROBLEME : copie tout le texte de cette fenetre et envoie-le a Claude. Rien n'est casse.
:fin
echo.
pause
