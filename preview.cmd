@echo off
cd /d "%~dp0"
where uv >nul 2>nul || (echo Install uv first: https://docs.astral.sh/uv/ & pause & exit /b 1)
if not exist .venv\Scripts\python.exe uv venv --python 3.12 || exit /b 1
uv pip install -r requirements.txt || exit /b 1
.venv\Scripts\python.exe sync_portraits.py
start "" "http://127.0.0.1:8765"
.venv\Scripts\python.exe preview.py
pause
