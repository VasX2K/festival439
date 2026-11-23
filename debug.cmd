@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set FESTIVAL_TOOLBAR=1
py -3 bootstrap.py
if errorlevel 1 pause
