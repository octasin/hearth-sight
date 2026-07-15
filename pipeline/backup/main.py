import hashlib
import shutil
from datetime import date
from pathlib import Path

from src.infra.core_hash import hash_file, hash_dir
from src.infra.paths import paths
from src.infra.product_db import product_db
from src.infra.logging import setup_logger, ErrorTracker


def run():
    logger = setup_logger("backup")
    tracker = ErrorTracker(logger)

    version_name = get_version_name(tracker)
    backup_hash_val = _compute_backup_hash(tracker)

    state = read_state(tracker)
    if state and state["version_name"] == version_name and state["backup_hash"] == backup_hash_val:
        tracker.info(f"Version {version_name} already backed up — skipping")
        tracker.summary_and_exit()
        return

    _do_backup(version_name, tracker)
    write_state(version_name, backup_hash_val, tracker)

    tracker.summary_and_exit()


def get_version_name(tracker):
    version_name = product_db.read_version_str()
    if product_db.is_error(version_name):
        tracker.fatal(
            f"Cannot read version from product.db: {product_db.error_message(version_name)}",
            "backup 失败",
            f"无法读取游戏版本: {product_db.error_message(version_name)}",
        )
    return version_name


def _compute_backup_hash(tracker):
    install_path = paths.game()
    if paths.is_error(install_path):
        tracker.fatal(
            f"Cannot locate game installation: {paths.error_message(install_path)}",
            "backup 失败",
            f"找不到游戏安装目录: {paths.error_message(install_path)}",
        )
    install_path = Path(install_path)

    dbf = install_path / "Data" / "Win" / "dbf.unity3d"
    strings_dir = install_path / "Strings"
    managed_dir = install_path / "Hearthstone_Data" / "Managed"

    if not dbf.is_file():
        tracker.fatal(f"dbf.unity3d not found: {dbf}", "backup 失败", f"dbf 不存在: {dbf}")
    if not strings_dir.is_dir():
        tracker.fatal(f"Strings directory not found: {strings_dir}", "backup 失败", f"Strings 目录不存在: {strings_dir}")
    if not managed_dir.is_dir():
        tracker.fatal(f"Managed directory not found: {managed_dir}", "backup 失败", f"Managed 目录不存在: {managed_dir}")

    h = hashlib.md5()
    hash_file(h, dbf)
    hash_dir(h, strings_dir)
    hash_dir(h, managed_dir)
    return h.hexdigest()


def _state_path():
    return paths.root() / "backups" / ".last_backup.toml"


def read_state(tracker):
    sp = _state_path()
    if not sp.exists():
        return None
    try:
        import tomllib
        return tomllib.loads(sp.read_text(encoding="utf-8"))
    except Exception as e:
        tracker.warn(f"Failed to read backup state file ({e}), will re-backup")
        return None


def write_state(version_name, backup_hash_val, tracker):
    sp = _state_path()
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text(
        f'version_name = "{version_name}"\nbackup_hash = "{backup_hash_val}"\n',
        encoding="utf-8",
    )
    tracker.info(f"Backup state updated: {sp}")


def _do_backup(version_name, tracker):
    install_path = Path(paths.game())
    today = date.today().isoformat()
    dest = paths.root() / "backups" / f"{version_name}_{today}"

    tracker.info(f"Backing up to {dest}...")

    if dest.exists():
        tracker.info(f"Removing existing backup directory: {dest}")
        shutil.rmtree(dest)

    dest.mkdir(parents=True, exist_ok=True)

    sources = [
        (install_path / "Data" / "Win" / "dbf.unity3d", dest / "dbf.unity3d", "dbf.unity3d"),
        (install_path / "Strings", dest / "Strings", "Strings/"),
        (install_path / "Hearthstone_Data" / "Managed", dest / "Managed", "Managed/"),
    ]

    for src, dst, label in sources:
        tracker.info(f"Copying {label}...")
        try:
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
        except OSError as e:
            tracker.fatal(f"Failed to copy {label}: {e}", "backup 失败", f"复制 {label} 失败: {e}")

    tracker.info(f"Backup complete: {dest}")
