@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [INFO] Sestaveni KONY STREAM Kodi 0.4.0
where py >nul 2>nul
if %errorlevel%==0 (py -3 VYDAT_NOVOU_VERZI.py) else (python VYDAT_NOVOU_VERZI.py)
if errorlevel 1 (
  echo [CHYBA] Vydani se nepodarilo pripravit.
  pause
  exit /b 1
)
echo [OK] Balicky a slozka docs jsou pripraveny.
pause
