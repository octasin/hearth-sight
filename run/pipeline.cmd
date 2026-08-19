@echo off
cd /d "%~dp0.."
uv run python -m src.run.pipeline
pause