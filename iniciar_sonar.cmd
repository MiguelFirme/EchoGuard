@echo off
cd /d "%~dp0"
py -3.11 -c "import sys" >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 nao encontrado. Confira a instalacao com: py -0p
  pause
  exit /b 1
)
py -3.11 desktop\sonar.py
if errorlevel 1 pause
