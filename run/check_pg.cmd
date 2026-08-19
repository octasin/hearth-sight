@echo off
cd /d "%~dp0.."
rem P2.7: pg_hba 已对本地连接配置 trust（2026-08-19），超管密码依赖已删除
echo === PG Pre-flight Check ===
echo.
uv run python -c "from src.infra.pg import ensure_running, diagnose; import logging; log = logging.getLogger('check'); log.addHandler(logging.StreamHandler()); log.setLevel(logging.INFO); ensure_running(log); diagnose(log, full=True)"
echo.
echo === Check complete ===
pause
