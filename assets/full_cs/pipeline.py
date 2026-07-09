import shutil
import subprocess
from pathlib import Path

from src.infra.paths import paths
from src.infra.product_db import product_db
from src.infra.core_hash import core_hash
from src.infra.logging import setup_logger, ErrorTracker


def main():
    logger = setup_logger("full_cs")
    tracker = ErrorTracker(logger)

    if _check_unchanged(tracker):
        tracker.info("Assembly-CSharp unchanged — skipping decompile")
        tracker.summary_and_exit()
        return

    dll = _step_get_dll(tracker)
    _step_decompile(dll, tracker)
    _step_verify(tracker)
    _step_write_version(tracker)

    tracker.summary_and_exit()


def _check_unchanged(tracker):
    """Return True if version file exists and matches current DLL hash."""
    output_dir = paths.root() / "artifacts" / "full_cs"
    version_file = output_dir / "version"
    if not version_file.exists():
        return False

    version_str = product_db.read_version_str()
    if product_db.is_error(version_str):
        return False

    hash_val = core_hash.compute()
    if core_hash.is_error(hash_val):
        return False

    expected = f"version_name: {version_str}\ncore_hash: {hash_val}\n"
    try:
        current = version_file.read_text(encoding="utf-8")
    except OSError:
        return False

    return current == expected


def _step_get_dll(tracker):
    tracker.info("Locating Assembly-CSharp.dll...")

    game_path = paths.game()
    if paths.is_error(game_path):
        tracker.fatal(
            f"Cannot locate game installation: {paths.error_message(game_path)}",
            "full_cs 失败",
            f"找不到游戏安装目录: {paths.error_message(game_path)}",
        )

    dll = Path(game_path) / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"
    if not dll.exists():
        tracker.fatal(
            f"Assembly-CSharp.dll not found: {dll}",
            "full_cs 失败",
            f"DLL 不存在: {dll}",
        )

    tracker.info(f"DLL found: {dll}")
    return dll


def _step_decompile(dll, tracker):
    tracker.info("Decompiling with ilspycmd...")

    if shutil.which("ilspycmd") is None:
        tracker.fatal(
            "ilspycmd not found on PATH",
            "full_cs 失败",
            "ilspycmd 未安装或不在 PATH 中",
        )

    output_dir = paths.root() / "artifacts" / "full_cs"
    if output_dir.exists():
        tracker.info(f"Removing old output: {output_dir}")
        shutil.rmtree(output_dir)

    result = subprocess.run(
        ["ilspycmd", str(dll), "-p", "-o", str(output_dir)],
        capture_output=True, text=True, encoding="utf-8", timeout=600,
    )

    if result.returncode != 0:
        stderr = result.stderr.strip() if result.stderr else "(no stderr)"
        tracker.fatal(
            f"ilspycmd failed with exit code {result.returncode}: {stderr}",
            "full_cs 失败",
            f"ilspycmd 反编译失败: {stderr}",
        )

    tracker.info(f"Decompiled to {output_dir}")
    return output_dir


def _step_verify(tracker):
    tracker.info("Verifying output...")

    output_dir = paths.root() / "artifacts" / "full_cs"
    cs_files = list(output_dir.glob("**/*.cs"))

    if not cs_files:
        tracker.fatal(
            "Decompilation produced no .cs files",
            "full_cs 失败",
            "反编译完成但未生成任何 .cs 文件",
        )

    tracker.info(f"OK — {len(cs_files)} .cs files written to {output_dir}")


def _step_write_version(tracker):
    tracker.info("Writing version file...")

    version_str = product_db.read_version_str()
    if product_db.is_error(version_str):
        tracker.error(f"version_str: {product_db.error_message(version_str)}")
        return

    hash_val = core_hash.compute()
    if core_hash.is_error(hash_val):
        tracker.error(f"core_hash: {core_hash.error_message(hash_val)}")
        return

    version_file = paths.root() / "artifacts" / "full_cs" / "version"
    version_file.write_text(
        f"version_name: {version_str}\ncore_hash: {hash_val}\n",
        encoding="utf-8",
    )
    tracker.info(f"Version file written: {version_file}")
