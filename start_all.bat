@echo off
start "Backend" cmd /k "%~dp0start_backend.bat"
timeout /t 2 /nobreak >nul
start "Frontend" cmd /k "%~dp0start_frontend.bat"
pause
