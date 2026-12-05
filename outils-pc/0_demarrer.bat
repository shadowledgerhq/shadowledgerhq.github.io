@echo off
rem POINT D'ENTREE UNIQUE, identique sur les 3 PC. Double-clique dessus : il fait tout (et on peut le relancer sans risque).
rem Il se place tout seul dans le dossier du depot (aucun chemin a regler, aucun "cd" a taper : double-clic suffit,
rem y compris depuis un raccourci ou un autre dossier).
cd /d "%~dp0.."
echo ============================================================
echo   Shadow Ledger : demarrage de ce PC
echo ============================================================
echo Dossier du depot utilise : %CD%
if not exist ".git" (
  echo.
  echo PROBLEME : ce dossier n'est pas le depot Git ^(pas de dossier .git^). Ne deplace pas outils-pc : garde-le dans shadowledgerhq.github.io.
  goto erreur
)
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
rem Fichiers modifies localement (donnees d'un passage interrompu...) : mis de cote puis remis automatiquement, rien n'est jete.
call "pipeline\pc\mettre_a_jour_code.bat"
if errorlevel 1 goto erreur
echo.
echo [3/6] Modules Python (long la premiere fois, ensuite rapide)...
py -3 -m pip install --quiet --disable-pip-version-check -r requirements-pc.txt
if errorlevel 1 goto erreur
echo OK
echo.
echo [4/6] ffmpeg et Tesseract...
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\outils_externes.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\installer_tessdata.ps1"
echo.
echo [5/6] Nom et tache planifiee de ce PC...
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\installer_reseau.ps1"
if errorlevel 1 goto erreur
echo.
echo [6/6] Test de la liaison avec GitHub...
py -3 pipeline\pc.py identite
py -3 pipeline\pc.py reseau
echo.
echo --- Diagnostic YouTube (cookies) de ce PC ---
py -3 pipeline\pc.py cookies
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
