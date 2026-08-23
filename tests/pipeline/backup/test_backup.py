"""意图源: docs/specs/pipeline/backup/spec.md（backup_hash 计算 / 状态判重 / 三源复制 / run 编排）。"""

import hashlib
from datetime import date
from unittest.mock import patch

import pytest

from src.infra import logging as infra_logging
from src.infra.core_hash import hash_dir, hash_file
from src.infra.paths import paths
from src.infra.product_db import product_db
from src.pipeline.backup import main as backup_main
from src.pipeline.backup.main import (
    _compute_backup_hash,
    _do_backup,
    get_version_name,
    read_state,
    write_state,
)


@pytest.fixture
def run_dir(tmp_path):
    """setup_logger 的落点钉到 tmp——run 级测试不写真实 logs/pipeline/。

    set_pipeline_run_dir(None) 无法复位（无条件 Path()），故直接钉私有全局并用
    patch 自动还原。
    """
    with patch.object(infra_logging, "_active_pipeline_run_dir", tmp_path):
        yield tmp_path


@pytest.fixture
def install_tree(tmp_path):
    """最小可备份安装树：dbf + Strings/ + Managed/ 三源齐备。"""
    install = tmp_path / "install"
    (install / "Data" / "Win").mkdir(parents=True)
    (install / "Data" / "Win" / "dbf.unity3d").write_bytes(b"dbf-bytes")
    (install / "Strings" / "enUS").mkdir(parents=True)
    (install / "Strings" / "enUS" / "GLOBAL.txt").write_bytes(b"en-global")
    (install / "Strings" / "zhCN").mkdir(parents=True)
    (install / "Strings" / "zhCN" / "GLOBAL.txt").write_bytes(b"zh-global")
    (install / "Hearthstone_Data" / "Managed").mkdir(parents=True)
    (install / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_bytes(b"dll-bytes")
    return install


# --- 获取版本（spec 步骤 1） ---


def test_get_version_name_passthrough(tracker):
    with patch.object(product_db, "read_version_str", return_value="36.0.0.245258"):
        assert get_version_name(tracker) == "36.0.0.245258"


def test_get_version_name_fatal_on_error(tracker):
    err = product_db._err("product.db not found")
    with patch.object(product_db, "read_version_str", return_value=err):
        with pytest.raises(SystemExit):
            get_version_name(tracker)


# --- backup_hash：dbf + Strings/* + Managed/*（spec 与 core_hash 的差异点） ---


def test_compute_backup_hash_covers_all_three_sources(tracker, install_tree):
    expected = hashlib.md5()
    hash_file(expected, install_tree / "Data" / "Win" / "dbf.unity3d")
    hash_dir(expected, install_tree / "Strings")
    hash_dir(expected, install_tree / "Hearthstone_Data" / "Managed")

    with patch.object(paths, "game", return_value=str(install_tree)):
        assert _compute_backup_hash(tracker) == expected.hexdigest()


def test_compute_backup_hash_fatal_when_source_missing(tracker, tmp_path):
    install = tmp_path / "empty-install"
    (install / "Data" / "Win").mkdir(parents=True)
    (install / "Data" / "Win" / "dbf.unity3d").write_bytes(b"dbf")
    # Strings/ 与 Managed/ 缺失

    with patch.object(paths, "game", return_value=str(install)):
        with pytest.raises(SystemExit):
            _compute_backup_hash(tracker)


# --- 状态文件（spec：判重与首次运行） ---


def test_read_state_none_when_file_missing(tmp_path, tracker):
    with patch.object(paths, "root", return_value=tmp_path):
        assert read_state(tracker) is None


def test_read_state_parses_valid_toml(tmp_path, tracker):
    (tmp_path / "backups").mkdir()
    (tmp_path / "backups" / ".last_backup.toml").write_text(
        'version_name = "36.0.0.245258"\nbackup_hash = "abc"\n', encoding="utf-8"
    )
    with patch.object(paths, "root", return_value=tmp_path):
        assert read_state(tracker) == {"version_name": "36.0.0.245258", "backup_hash": "abc"}


def test_read_state_none_on_corrupt_file_with_warn(tmp_path, tracker):
    (tmp_path / "backups").mkdir()
    (tmp_path / "backups" / ".last_backup.toml").write_text("not valid toml {{{", encoding="utf-8")
    with patch.object(paths, "root", return_value=tmp_path),          patch.object(tracker, "warn") as warn_mock:
        assert read_state(tracker) is None
    warn_mock.assert_called_once()  # spec warn 场景：读取失败跳过判重、重新备份


def test_write_state_writes_toml(tmp_path, tracker):
    with patch.object(paths, "root", return_value=tmp_path):
        write_state("36.0.0.245258", "abc", tracker)
    content = (tmp_path / "backups" / ".last_backup.toml").read_text("utf-8")
    assert 'version_name = "36.0.0.245258"' in content
    assert 'backup_hash = "abc"' in content


# --- 复制（spec 步骤 3：三源 → backups/<version>_<date>/） ---


def test_do_backup_copies_three_sources(tracker, install_tree, tmp_path):
    with patch.object(paths, "game", return_value=str(install_tree)), \
         patch.object(paths, "root", return_value=tmp_path):
        _do_backup("36.0.0.245258", tracker)

    dest = tmp_path / "backups" / f"36.0.0.245258_{date.today().isoformat()}"
    assert (dest / "dbf.unity3d").read_bytes() == b"dbf-bytes"
    assert (dest / "Strings" / "zhCN" / "GLOBAL.txt").read_bytes() == b"zh-global"
    assert (dest / "Managed" / "Assembly-CSharp.dll").read_bytes() == b"dll-bytes"


def test_do_backup_overwrites_existing_dest(tracker, install_tree, tmp_path):
    """spec：同版本同日重跑目录已存在 → 覆盖（rmtree 重建，仅手动删状态文件场景可达）。"""
    dest = tmp_path / "backups" / f"36.0.0.245258_{date.today().isoformat()}"
    dest.mkdir(parents=True)
    (dest / "stale.cs").write_text("// stale")

    with patch.object(paths, "game", return_value=str(install_tree)),          patch.object(paths, "root", return_value=tmp_path):
        _do_backup("36.0.0.245258", tracker)

    assert not (dest / "stale.cs").exists()
    assert (dest / "dbf.unity3d").read_bytes() == b"dbf-bytes"


# --- run 编排（spec 步骤 2：判重 skip / 不匹配 / 首次运行） ---


def _patched_run(state):
    return (
        patch.object(backup_main, "get_version_name", return_value="36.0.0.245258"),
        patch.object(backup_main, "_compute_backup_hash", return_value="abc"),
        patch.object(backup_main, "read_state", return_value=state),
    )


def test_run_skips_when_version_and_hash_match(tracker, run_dir):
    p1, p2, p3 = _patched_run({"version_name": "36.0.0.245258", "backup_hash": "abc"})
    with p1, p2, p3, \
         patch.object(backup_main, "_do_backup") as do_backup, \
         patch.object(backup_main, "write_state") as write_state:
        with pytest.raises(SystemExit) as exc:
            backup_main.run()
    assert exc.value.code == 0
    do_backup.assert_not_called()
    write_state.assert_not_called()


def test_run_backs_up_when_hash_differs(tracker, run_dir):
    p1, p2, p3 = _patched_run({"version_name": "36.0.0.245258", "backup_hash": "stale"})
    with p1, p2, p3, \
         patch.object(backup_main, "_do_backup") as do_backup, \
         patch.object(backup_main, "write_state") as write_state:
        with pytest.raises(SystemExit):
            backup_main.run()
    do_backup.assert_called_once()
    assert write_state.call_args.args[:2] == ("36.0.0.245258", "abc")


def test_run_backs_up_on_first_run(tracker, run_dir):
    p1, p2, p3 = _patched_run(None)
    with p1, p2, p3, \
         patch.object(backup_main, "_do_backup") as do_backup:
        with pytest.raises(SystemExit):
            backup_main.run()
    do_backup.assert_called_once()
