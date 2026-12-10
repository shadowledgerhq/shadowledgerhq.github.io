@echo off
rem 10/12 : auto-reparation SILENCIEUSE du depot, appelee par lancer_pc.bat avant chaque passage planifie (aucune question, aucun pause).
rem Meme logique que outils-pc\0_reparer_et_lancer.bat (etapes 1-3) : verrou git oublie, fusion/rebase a moitie faits, commits locaux hors main.
rem Ne perd rien : copie du travail en cours dans logs\avant_reparation_*.patch, commits locaux dans une branche sauvegarde/...
cd /d "%~dp0\..\.."
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%t"
if not defined STAMP set "STAMP=sansdate"
rem Git deja actif (autre passage) : on ne touche a rien
tasklist /fi "imagename eq git.exe" 2>nul | find /i "git.exe" >nul
if not errorlevel 1 (echo [reparer_depot] git actif, rien touche & exit /b 0)
if exist ".git\index.lock" (echo [reparer_depot] verrou git oublie supprime & del /f /q ".git\index.lock")
if exist ".git\MERGE_HEAD" (
  git diff HEAD --binary > "logs\avant_reparation_%STAMP%.patch" 2>nul
  echo [reparer_depot] fusion a moitie faite annulee ^(copie logs\avant_reparation_%STAMP%.patch^)
  git merge --abort
)
if exist ".git\rebase-merge" (echo [reparer_depot] rebase a moitie fait annule & git rebase --abort)
if exist ".git\rebase-apply" (echo [reparer_depot] rebase a moitie fait annule & git rebase --abort)
if exist ".git\CHERRY_PICK_HEAD" git cherry-pick --abort
git fetch origin main >nul 2>nul
if errorlevel 1 exit /b 0
git merge-base --is-ancestor HEAD origin/main
if errorlevel 1 (
  git branch "sauvegarde/avant-reparation-%STAMP%" HEAD
  echo [reparer_depot] commits locaux hors main sauvegardes : branche sauvegarde/avant-reparation-%STAMP%
)
exit /b 0
