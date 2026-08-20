@echo off
cd /d "%~dp0.."
uv run python -m src.run.todo
if errorlevel 1 pause
