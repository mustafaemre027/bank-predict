@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0..\..\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo BankTech klasorunu bank-predict klasorunun icine cikarin.
  pause
  exit /b 1
)
"%PY%" -B -X utf8 "%~dp0baslat.py"
if errorlevel 1 pause
