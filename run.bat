@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" goto nosetup
"venv\Scripts\python.exe" app.py
if errorlevel 1 echo ERROR: The application stopped with an error. See the messages above and logs\overheat.log
pause
exit /b

:nosetup
echo ERROR: Setup has not been run. Run  .\setup.bat  first.
pause
exit /b 1
