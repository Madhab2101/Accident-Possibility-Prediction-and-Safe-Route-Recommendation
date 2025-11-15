@echo off
call .venv\Scripts\activate.bat
uvicorn backend.app.main:app --reload --port 8000
pause
