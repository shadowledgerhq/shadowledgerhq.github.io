@echo off
rem 09/12 : double-clic sur un PC resté muet. Rassemble les preuves (arrêts Windows, tâches, journal) et les envoie au dépôt
rem (data/pcs/diagnostic-<nom>.txt) pour analyse : rien à copier. Lecture seule, sauf ce fichier.
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "pipeline\pc\diagnostic_arret.ps1"
py -3 pipeline\pc.py diagnostic-arret
echo.
pause
