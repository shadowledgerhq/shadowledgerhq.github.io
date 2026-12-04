@echo off
rem Une seule fois par PC : donne son nom a ce PC (perso / lycee / boulot), cree la tache planifiee, teste la liaison avec GitHub.
cd /d "%~dp0.."
echo === Shadow Ledger : installation de ce PC dans le reseau de 3 PC ===
git checkout -- data
git pull origin main
if errorlevel 1 goto erreur
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\installer_reseau.ps1"
if errorlevel 1 goto erreur
echo.
echo --- Test de la liaison avec GitHub ---
py -3 pipeline\pc.py reseau
echo.
echo Si tu vois "Battement envoye : OUI" ci-dessus, c'est bon. Sinon copie tout ce texte a Claude.
pause
exit /b 0
:erreur
echo.
echo ERREUR : copie tout ce texte a Claude. Rien de grave n'a ete casse.
pause
exit /b 1
