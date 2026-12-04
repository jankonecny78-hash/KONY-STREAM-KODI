@echo off
chcp 65001 >nul
title KONY STREAM - vydani pro GitHub
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 VYDAT_NOVOU_VERZI.py) else (python VYDAT_NOVOU_VERZI.py)
if errorlevel 1 (color 0C & echo [CHYBA] Generovani repozitare selhalo.) else (color 0A & echo [OK] Obsah slozky docs je pripraven.)
pause
