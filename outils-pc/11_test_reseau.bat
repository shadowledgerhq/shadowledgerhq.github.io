@echo off
rem Montre quels PC sont vus par GitHub (battement de coeur) et envoie celui de ce PC. Lecture seule pour les donnees.
cd /d "%~dp0.."
py -3 pipeline\pc.py reseau
echo.
pause
