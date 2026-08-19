@echo off
cd /d "%~dp0.."
echo === Snapshot Recovery ===
echo.
uv run python -m src.run.recover
echo.
echo === Done ===
pause
