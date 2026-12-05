@echo off
rem Reapplique les horaires des taches planifiees de CE PC (perso : 08:00, 16:00, 00:00 [mercredi 23:30] + jeudi 02:00 ;
rem boulot : toutes les 2 h de 08:40 a 22:40 ; lycee : toutes les 4 h de 09:10 a 21:10). 0_demarrer.bat le fait deja seul apres un changement d horaire.
cd /d "%~dp0.."
git pull origin main
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\installer_reseau.ps1" -Forcer
echo.
powershell -NoProfile -Command "Get-ScheduledTask -TaskName 'ShadowLedger PC*' | Get-ScheduledTaskInfo | Select-Object TaskName, NextRunTime | Format-Table -AutoSize"
pause
