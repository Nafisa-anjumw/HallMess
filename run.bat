@echo off
REM Double-click this file. It sets everything up and starts HallMess.
cd /d "%~dp0"
if not exist .venv ( python -m venv .venv )
call .venv\Scripts\activate.bat
pip install -r requirements.txt
echo.
echo Starting HallMess...  open http://127.0.0.1:8000  (API docs: /docs)
start "" http://127.0.0.1:8000
uvicorn app.main:app
pause
