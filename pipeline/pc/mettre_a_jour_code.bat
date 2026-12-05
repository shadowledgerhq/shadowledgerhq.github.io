@echo off
rem Met le code a jour (git pull) SANS jamais jeter un fichier local : appele par 0_demarrer.bat, lancer_pc.bat et 1_mettre_a_jour.bat.
rem Fichiers locaux modifies (donnees d'un passage interrompu...) : mis de cote (git stash), pull, puis remis. Si le remettre est impossible
rem (conflit avec la nouvelle version), l'arbre est remis propre et les fichiers restent dans "git stash" : sans danger, Claude les regardera.
rem Code de retour : 0 = a jour, 1 = pull impossible (reseau, conflit).
cd /d "%~dp0\..\.."
set "sale="
for /f "delims=" %%i in ('git status --porcelain') do set "sale=1"
if defined sale git stash push --include-untracked -m "mise a jour auto %DATE% %TIME%"
git pull --rebase origin main
set "rc=%errorlevel%"
if %rc% neq 0 git rebase --abort >nul 2>nul
if defined sale git stash pop || (git reset --hard HEAD >nul 2>nul & echo [fichiers locaux laisses dans "git stash"])
exit /b %rc%
