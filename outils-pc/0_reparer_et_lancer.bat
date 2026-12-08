@echo off
rem ======================================================================================================
rem  0_reparer_et_lancer.bat (07/12/2026) : UN double-clic = depot remis a jour + passage complet.
rem  - Trouve tout seul le depot (perso, lycee, boulot), meme lance depuis un autre dossier ou un raccourci.
rem  - Ne perd RIEN : fichiers modifies -> "git stash" ; commits locaux -> branche "sauvegarde/..." ;
rem    fusion ou rebase a moitie fait -> annule (copie dans logs\avant_reparation_*.patch).
rem  - Recupere origin/main par fetch + merge (pas de rebase), sinon force seulement le CODE (pipeline, outils-pc).
rem  - Puis : modules Python, raccourci sur le Bureau, passage complet (pc.py daily).
rem  Il se recopie d'abord dans %TEMP% : la mise a jour peut donc remplacer ce fichier sans casser la fenetre.
rem ======================================================================================================
setlocal EnableExtensions
if /i "%~1"=="--copie" goto copie

set "DEPOT="
if exist "%~dp0..\.git" for %%D in ("%~dp0..") do set "DEPOT=%%~fD"
for %%D in ("%USERPROFILE%\shadowledgerhq.github.io" "%USERPROFILE%\Documents\shadowledgerhq.github.io" "C:\Users\alexisweber\shadowledgerhq.github.io" "C:\Users\moniq\Documents\shadowledgerhq.github.io" "C:\Users\Eleve\shadowledgerhq.github.io") do if not defined DEPOT if exist "%%~D\.git" set "DEPOT=%%~fD"
if not defined DEPOT (
  echo PROBLEME : depot shadowledgerhq.github.io introuvable sur ce PC.
  echo Copie tout le texte de cette fenetre et envoie-le a Claude.
  pause
  exit /b 1
)
copy /y "%~f0" "%TEMP%\sla_reparer_et_lancer.bat" >nul 2>nul
if errorlevel 1 goto travail
"%TEMP%\sla_reparer_et_lancer.bat" --copie "%DEPOT%"

:copie
set "DEPOT=%~2"

:travail
cd /d "%DEPOT%"
if errorlevel 1 goto probleme
echo ============================================================
echo   Shadow Ledger : reparer et lancer
echo ============================================================
echo PC : %COMPUTERNAME%     Depot : %CD%
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%t"
if not defined STAMP set "STAMP=sansdate"
if not exist logs mkdir logs

echo.
echo [1/6] Passage deja en cours ?
if not exist "logs\pc.lock" goto pas_de_verrou
powershell -NoProfile -Command "try { $d = Get-Content 'logs\pc.lock' -Raw | ConvertFrom-Json; $age = ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() - [double]$d.debut) / 3600; if ($d.pid -and $age -lt 12 -and (Get-Process -Id ([int]$d.pid) -ErrorAction SilentlyContinue)) { exit 3 } } catch { }; exit 0"
if errorlevel 3 (
  echo Un passage tourne deja sur ce PC : rien n'est touche. Relance ce fichier quand il sera fini.
  goto fin
)
:pas_de_verrou
tasklist /fi "imagename eq git.exe" 2>nul | find /i "git.exe" >nul
if not errorlevel 1 (
  echo Git travaille deja sur ce PC : rien n'est touche. Relance ce fichier dans quelques minutes.
  goto fin
)
if exist ".git\index.lock" (
  echo Verrou git oublie par un passage interrompu : supprime.
  del /f /q ".git\index.lock"
)
echo OK

echo.
echo [2/6] Etat git a moitie fini ?
if exist ".git\MERGE_HEAD" (
  git diff HEAD --binary > "logs\avant_reparation_%STAMP%.patch" 2>nul
  echo Fusion a moitie faite : annulee. Copie : logs\avant_reparation_%STAMP%.patch
  git merge --abort
)
if exist ".git\rebase-merge" (
  echo Rebase a moitie fait : annule.
  git rebase --abort
)
if exist ".git\rebase-apply" (
  echo Rebase a moitie fait : annule.
  git rebase --abort
)
if exist ".git\CHERRY_PICK_HEAD" git cherry-pick --abort
echo OK

echo.
echo [3/6] Fichiers locaux mis de cote...
set "SALE="
for /f "delims=" %%i in ('git status --porcelain') do set "SALE=1"
if not defined SALE (
  echo Aucun fichier modifie.
  goto propre
)
git stash push --include-untracked -m "reparer_et_lancer %STAMP%"
if errorlevel 1 (
  echo Impossible de mettre les fichiers de cote : rien d'autre n'est touche.
  goto probleme
)
echo Fichiers mis de cote dans "git stash" ^(reparer_et_lancer %STAMP%^).
:propre

echo.
echo [4/6] Recuperation du code depuis GitHub...
set "essai=0"
:fetch
git fetch origin main
if not errorlevel 1 goto fetch_ok
set /a essai+=1
if %essai% GEQ 3 (
  echo Pas de reseau vers GitHub apres 3 essais.
  goto remettre
)
echo Reseau : nouvel essai dans 30 s...
ping -n 31 127.0.0.1 >nul
goto fetch
:fetch_ok
git merge-base --is-ancestor HEAD origin/main
if errorlevel 1 (
  git branch "sauvegarde/avant-reparation-%STAMP%" HEAD
  echo Commits locaux sauvegardes dans la branche sauvegarde/avant-reparation-%STAMP%
)
git merge --no-edit origin/main
if not errorlevel 1 goto remettre
git merge --abort
echo Conflit : nouvel essai en gardant la version de GitHub sur les lignes en conflit...
git merge --no-edit -X theirs origin/main
if not errorlevel 1 goto remettre
git merge --abort
echo Fusion impossible : seul le CODE est remis sur la version de GitHub ^(donnees du PC intactes^).
git checkout origin/main -- pipeline outils-pc requirements-pc.txt
git commit -q -m "PC: code remis sur origin/main (0_reparer_et_lancer)"

:remettre
if not defined SALE goto verifier
git stash pop
if errorlevel 1 (
  git reset -q --hard HEAD
  echo Fichiers mis de cote laisses dans "git stash" ^(rien n'est perdu^).
)

:verifier
echo.
echo [5/6] Verification de la version...
git log -1 --format="GitHub (origin/main) : %%h  %%ci  %%s" origin/main
git merge-base --is-ancestor origin/main HEAD
if not errorlevel 1 (
  echo VERIFIE : ce PC a toute la derniere version.
  goto installer
)
git diff --quiet origin/main HEAD -- pipeline outils-pc
if not errorlevel 1 (
  echo VERIFIE : le code est a jour ^(les donnees seront fusionnees par le passage^).
  goto installer
)
echo PROBLEME : le code n'est pas a jour.
goto probleme

:installer
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
py -3 -m pip install --quiet --disable-pip-version-check -r requirements-pc.txt
set "RACC="
for /f "delims=" %%p in ('powershell -NoProfile -Command "[Environment]::GetFolderPath('Desktop')"') do set "RACC=%%p\SLA - reparer et lancer.lnk"
if defined RACC if not exist "%RACC%" (
  powershell -NoProfile -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:RACC); $s.TargetPath = $env:DEPOT + '\outils-pc\0_reparer_et_lancer.bat'; $s.WorkingDirectory = $env:DEPOT + '\outils-pc'; $s.Save()"
  echo Raccourci cree sur le Bureau : "SLA - reparer et lancer"
)

echo.
echo [6/6] Passage complet...
py -3 pipeline\pc.py daily
if errorlevel 1 goto probleme
echo.
echo TERMINE.
goto fin

:probleme
echo.
echo PROBLEME : copie tout le texte de cette fenetre et envoie-le a Claude. Rien n'est perdu.
:fin
echo.
pause
exit /b 0
