@echo off
setlocal
cd /d "%~dp0"
echo === Over Heat Intelligence AI setup ===

set "PY="
py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>&1 && set "PY=python"
if not defined PY goto nopython

if exist "venv\Scripts\python.exe" "venv\Scripts\python.exe" -c "import sys" >nul 2>&1 || rmdir /s /q venv
if not exist "venv\Scripts\python.exe" %PY% -m venv venv
if not exist "venv\Scripts\python.exe" goto novenv

"venv\Scripts\python.exe" -m pip install --upgrade pip
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto nopip
"venv\Scripts\python.exe" -c "import flask, pandas, numpy, sklearn, openpyxl, reportlab"
if errorlevel 1 goto nopip

echo.
echo Setup finished. Now run:  .\run.bat
pause
exit /b 0

:nopython
echo ERROR: Python 3.10 or newer was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
goto fail
:novenv
echo ERROR: The virtual environment could not be created in the venv folder.
goto fail
:nopip
echo ERROR: Installing the packages failed. Read the messages above, check your internet connection and run setup.bat again.
:fail
pause
exit /b 1
