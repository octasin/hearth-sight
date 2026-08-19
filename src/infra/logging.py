"""Logging setup and error tracking.

ErrorTracker does NOT inherit InfraModule. It serves a different role:
accumulating errors and emitting summary/fatal logic — not returning
error-or-data to callers. It is consumed by every pipeline step regardless
of whether the step uses InfraModule sentinels, exceptions, or None returns.

Pipeline step logs are written into a per-run directory under logs/pipeline/.
The orchestrator calls set_pipeline_run_dir() before running steps, so each
step's setup_logger(name) automatically lands in the right directory. When no
run dir is set (standalone scripts), the log_dir parameter is used directly.
"""

import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

_active_pipeline_run_dir: Path | None = None


def set_pipeline_run_dir(run_dir: str | Path):
    """Set the active pipeline run directory for all subsequent setup_logger calls."""
    global _active_pipeline_run_dir
    _active_pipeline_run_dir = Path(run_dir)


def _pipeline_log_base() -> Path:
    from src.infra.paths import paths
    return paths.root() / "logs" / "pipeline"


def rotate_pipeline_logs(max_keep: int = 5):
    """Remove old pipeline run directories, keeping the ``max_keep`` most recent."""
    base = _pipeline_log_base()
    if not base.is_dir():
        return
    dirs = sorted(
        [d for d in base.iterdir() if d.is_dir() and _is_timestamp_dir(d.name)],
        reverse=True,
    )
    for stale in dirs[max_keep:]:
        _rmtree(stale)


def _is_timestamp_dir(name: str) -> bool:
    """Check if a directory name matches the YYYY-MM-DD_HH-MM pattern."""
    try:
        datetime.strptime(name, "%Y-%m-%d_%H-%M")
        return True
    except ValueError:
        return False


def _rmtree(dirpath: Path):
    """Remove a directory tree, ignoring errors."""
    import shutil
    try:
        shutil.rmtree(dirpath)
    except OSError:
        pass


def setup_logger(name: str, log_dir: str | None = None) -> logging.Logger:
    logger = logging.getLogger(name)
    # Clear handlers on re-entry (pipeline may import + run a step multiple times)
    logger.handlers.clear()
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    effective_dir = _active_pipeline_run_dir or (Path(log_dir) if log_dir else _pipeline_log_base())
    log_path = Path(effective_dir) / f"{name}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # File handler: DEBUG
    fh = logging.FileHandler(str(log_path), encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fmt = logging.Formatter("%(message)s")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    # Console handler: INFO
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    sep = "=" * 64
    logger.info(sep)
    logger.info(f"[START] {name} — {datetime.now(timezone.utc).isoformat()}")

    return logger


def _format_msg(level: str, msg: str) -> str:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"{ts} [{level}] {msg}"


class ErrorTracker:
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.error_count = 0

    def info(self, msg: str):
        self.logger.info(_format_msg("INFO", msg))

    def warn(self, msg: str):
        self.logger.warning(_format_msg("WARN", msg))

    def error(self, msg: str):
        self.error_count += 1
        self.logger.error(_format_msg("ERROR", msg))

    def fatal(self, log_msg: str, toast_title: str, toast_body: str | None = None, exit_code: int = 1):
        self.logger.error(_format_msg("FATAL", log_msg))
        try:
            _toast(toast_title, toast_body or log_msg)
        except Exception:
            pass
        sys.exit(exit_code)

    def summary_and_exit(self):
        self.logger.info(_format_msg("INFO", f"{self.error_count} errors"))
        self.logger.info("[END]")
        # exit code 2 = completed with errors (pipeline continues)
        # exit code 0 = clean completion
        exit_code = 2 if self.error_count > 0 else 0
        sys.exit(exit_code)


def _toast(title: str, body: str):
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return
    try:
        from win10toast import ToastNotifier
        ToastNotifier().show_toast(title, body, duration=5, threaded=True)
        return
    except ImportError:
        pass
    try:
        import subprocess
        # 用环境变量传参，彻底避免 PowerShell 字符串插值注入
        # 双引号字符串内 $() / $env: / ` 均可被利用执行任意命令
        env = os.environ.copy()
        env["_TOAST_TITLE"] = title
        env["_TOAST_BODY"] = body
        script = (
            f'[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications,'
            f' ContentType = WindowsRuntime] > $null;'
            f'$template = [Windows.UI.Notifications.ToastNotificationManager]::'
            f'GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);'
            f'$textNodes = $template.GetElementsByTagName("text");'
            f'$textNodes.Item(0).AppendChild($template.CreateTextNode($env:_TOAST_TITLE)) > $null;'
            f'$textNodes.Item(1).AppendChild($template.CreateTextNode($env:_TOAST_BODY)) > $null;'
            f'$toast = [Windows.UI.Notifications.ToastNotification]::new($template);'
            f'[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Claude").Show($toast)'
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, timeout=10, env=env
        )
    except Exception:
        pass
