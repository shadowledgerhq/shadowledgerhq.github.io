@echo off
rem Lance un passage du PC : lancer_pc.bat daily   |   lancer_pc.bat weekly   |   lancer_pc.bat daily relance (relance anti-bot)
rem Appelé par le Planificateur de tâches (voir installer_taches.ps1). Journal : logs\pc.log
cd /d "%~dp0\..\.."
if not exist logs mkdir logs
set PYTHONIOENCODING=utf-8
echo ===== %date% %time% passage %1 %2 >> logs\pc.log
rem 01/12 : crash « ImportError » du 30/11 19:30 (fichiers du pipeline à moitié mis à jour) : on vérifie que le code s'importe, sinon on attend, on refait un pull et on réessaie (3 fois)
rem 02/12 : pull AVANT de lancer Python (le code chargé en mémoire était celui de la veille : la pause anti-bot poussée à 20:04 n'a pas été appliquée à la relance de 20:30)
rem 10/12 : auto-reparation du depot (verrou, fusion/rebase a moitie faits) avant la mise a jour : plus de double-clic « reparer et lancer » a faire a la main
call "%~dp0reparer_depot.bat" >> logs\pc.log 2>&1
call "%~dp0mettre_a_jour_code.bat" >> logs\pc.log 2>&1
rem 10/12 : premier passage apres un demarrage de Windows (< 2 h) : releve des arrets/demarrages/mises a jour dans data\pcs\diagnostic-<PC>.txt (pousse avec les donnees)
powershell -NoProfile -ExecutionPolicy Bypass -Command "if ((Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime -lt (New-TimeSpan -Hours 2)) { & '%~dp0diagnostic_arret.ps1' -Sortie 'data\pcs\diagnostic-%COMPUTERNAME%.txt' }" >> logs\pc.log 2>&1
rem 05/12 : nouveaux horaires des taches appliques tout seuls (une fois, quand taches_version change ; aucune question posee)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer_reseau.ps1" -Auto >> logs\pc.log 2>&1
rem 25/12 : rien sur le Bureau : anciens raccourcis du projet retires tout seuls
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0nettoyer_bureau.ps1" >> logs\pc.log 2>&1
set /a essai=0
:verif
py -3 -c "import sys; sys.path.insert(0,'pipeline'); import pc" >> logs\pc.log 2>&1
if %errorlevel%==0 goto lancer
set /a essai+=1
echo ===== code non importable, essai %essai%/3 >> logs\pc.log
if %essai% GEQ 3 goto lancer
rem 05/12 : le code local peut rester melange (crash raison_zero du pc boulot) : on remet le code sur origin/main (donnees intactes)
call "%~dp0reparer_code.bat" >> logs\pc.log 2>&1
if %essai% GEQ 2 ping -n 91 127.0.0.1 >nul
goto verif
:lancer
py -3 pipeline\pc.py %1 %2 --planifie >> logs\pc.log 2>&1
exit /b %errorlevel%
