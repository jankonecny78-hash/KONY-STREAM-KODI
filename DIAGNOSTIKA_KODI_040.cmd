@echo off
chcp 65001 >nul
pushd "%~dp0"
title KONY STREAM KODI - Diagnostika 040
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0DIAGNOSTIKA_KODI_040.ps1"
echo.
pause
popd
