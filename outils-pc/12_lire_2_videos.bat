@echo off
rem Lit UNIQUEMENT 2 videos (08/12/2026) : la 2e d'INVINCIBLE_YT (DRrkqD-fOIw) et celle de Lost AJ (ib33fX1kB_Q).
rem Retraitement complet (--refaire) avec images et textes OCR gardes (--garder-ocr, publies dans docs/essais/ocr).
rem --toute-la-file : ignore la repartition par PC. Verrou de passage, jeton YouTube et pause anti-bot restent respectes :
rem si un passage tourne deja ou si l'adresse est en pause, le message l'indique et rien n'est contourne.
cd /d "%~dp0.."
py -3 pipeline\pc.py daily --toute-la-file --refaire --garder-ocr --video DRrkqD-fOIw --video ib33fX1kB_Q
echo.
echo Code de sortie : %ERRORLEVEL%  (3 = un autre passage tourne deja : attendre sa fin puis relancer)
pause
