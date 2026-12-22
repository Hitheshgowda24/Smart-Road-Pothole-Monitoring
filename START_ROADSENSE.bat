@echo off
cd /d "%~dp0"
powershell.exe -ExecutionPolicy Bypass -File "%~dp0start-app.ps1"
if errorlevel 1 pause
