@echo off
rem 05/12 : appele par lancer_pc.bat quand le code ne s'importe pas (crash "cannot import name" du pc boulot a 18h00).
rem Remet les fichiers de CODE (pipeline, outils-pc) sur origin/main. Les donnees (data\) ne sont jamais touchees.
rem Note laissee dans logs\code_repare.txt : le passage suivant l'ecrit en tete de son rapport ("Code repare").
cd /d "%~dp0\..\.."
git fetch origin main || exit /b 1
git checkout origin/main -- pipeline outils-pc || exit /b 1
if not exist logs mkdir logs
echo %DATE% %TIME% : code non importable au lancement, code (pipeline, outils-pc) remis sur origin/main> logs\code_repare.txt
exit /b 0
