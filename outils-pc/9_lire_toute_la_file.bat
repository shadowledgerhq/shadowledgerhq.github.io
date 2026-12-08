@echo off
rem Lit TOUTE la file de videos de ce PC, y compris la part des autres PC (08/12/2026).
rem Les verrous par video evitent les doublons ; le jeton YouTube (un seul telechargement a la fois) et la pause anti-bot restent respectes.
rem Limite par passage : pc.max_videos (25) ; relancer ce fichier si la file n'est pas vide.
cd /d "%~dp0.."
py -3 pipeline\pc.py daily --toute-la-file
echo.
pause
