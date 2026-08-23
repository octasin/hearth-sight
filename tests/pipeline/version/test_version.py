"""意图源: docs/specs/pipeline/version/spec.md（获取版本号 / core_hash / 判重写入）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.core_hash import core_hash
from src.infra.product_db import product_db
from src.pipeline.version.main import (
    step_compute_core_hash,
    step_get_version_name,
    step_upsert,
)


def test_get_version_name_passthrough(tracker):
    with patch.object(product_db, "read_version_str", return_value="1.2.3.5"):
        assert step_get_version_name(tracker) == "1.2.3.5"


def test_get_version_name_fatal_on_error(tracker):
    err = product_db._err("product.db not found")
    with patch.object(product_db, "read_version_str", return_value=err):
        with pytest.raises(SystemExit):
            step_get_version_name(tracker)


def test_compute_core_hash_passthrough(tracker):
    with patch.object(core_hash, "compute", return_value="deadbeef"):
        assert step_compute_core_hash(tracker) == "deadbeef"


def test_compute_core_hash_fatal_on_error(tracker):
    err = core_hash._err("dbf.unity3d not found")
    with patch.object(core_hash, "compute", return_value=err):
        with pytest.raises(SystemExit):
            step_compute_core_hash(tracker)


def test_upsert_inserts_new_version(tracker):
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchone.side_effect = [None, (42,)]

    assert step_upsert(conn, "1.2.3.5", "deadbeef", tracker) == 42

    # 判重键是 (version_name, core_hash) 两列——version_name 相同 core_hash 不同（暗改）走插入分支
    sql, params = cur.execute.call_args_list[0].args
    assert "version_name = %s AND core_hash = %s" in sql
    assert params == ("1.2.3.5", "deadbeef")
    conn.commit.assert_called_once()


def test_upsert_returns_existing_id_without_insert(tracker):
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchone.return_value = (7,)

    assert step_upsert(conn, "1.2.3.5", "deadbeef", tracker) == 7

    assert cur.execute.call_count == 1  # 仅判重 SELECT，不重复插入
    conn.commit.assert_not_called()
