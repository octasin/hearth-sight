"""pg——连接配置、进程管理（pid/服务）、verify_integrity 双侧校验、诊断编排。

意图源: docs/specs/infra/pg/spec.md + docs/notes/pg-pitfalls.md §表损坏 vs 索引
损坏（"索引侧已制度化——verify_integrity 做 amcheck 全索引校验并失败自动
REINDEX"）。legacy 覆盖广；monkeypatch 三处改 patch、深嵌套 with 收敛为
ExitStack helper；_verify_indexes 的调度三分支与 seqscan REINDEX 修复路径
（pg-pitfalls 点名的制度化机制）零覆盖——本版补齐。
"""

import logging
import subprocess
from collections import namedtuple
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.infra.pg import (
    _connect,
    _detect_data_dir,
    _load_config,
    _pid_is_alive,
    _read_pid,
    _verify_indexes,
    cleanup_stale_pid,
    connect,
    diagnose,
    ensure_running,
    get_pg_connection_with_retry,
    is_running,
    kill_stuck_postgres,
    register_types,
    verify_integrity,
)

_PG = "src.infra.pg"
_CFG = {"host": "h", "port": 5432, "dbname": "d", "user": "u", "password": "p"}


class TestReadPid:
    def test_valid_pid(self, tmp_path):
        (tmp_path / "postmaster.pid").write_text("1234\n/other/data\n")
        assert _read_pid(tmp_path) == 1234

    @pytest.mark.parametrize("content", ["", "not_a_pid\nother", "   \nother"])
    def test_invalid_content_returns_none(self, tmp_path, content):
        (tmp_path / "postmaster.pid").write_text(content)
        assert _read_pid(tmp_path) is None

    def test_missing_file(self, tmp_path):
        assert _read_pid(tmp_path) is None


class TestPidIsAlive:
    def test_alive_and_dead(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = "postgres.exe  1234  Console  ..."
            assert _pid_is_alive(1234) is True
            mock_run.return_value.stdout = "INFO: No tasks are running."
            assert _pid_is_alive(5678) is False

    def test_empty_stdout_and_error(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = ""
            assert _pid_is_alive(1234) is False
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 5)):
            assert _pid_is_alive(1234) is False


class TestCleanupStalePid:
    def test_no_pid_file(self, tmp_path):
        logger = MagicMock()
        assert cleanup_stale_pid(tmp_path, logger) is False
        logger.info.assert_not_called()

    def test_pid_alive_no_cleanup(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("1234\n")
        logger = MagicMock()
        with patch(f"{_PG}._pid_is_alive", return_value=True):
            assert cleanup_stale_pid(tmp_path, logger) is False
        assert pid_file.exists()

    def test_pid_dead_cleanup(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("1234\n")
        logger = MagicMock()
        with patch(f"{_PG}._pid_is_alive", return_value=False):
            assert cleanup_stale_pid(tmp_path, logger) is True
        assert not pid_file.exists()
        logger.info.assert_called_once()


class TestDetectDataDir:
    def test_explicit_data_dir_in_config(self):
        assert _detect_data_dir({"data_dir": "C:/custom/pg/data"}) == Path("C:/custom/pg/data")

    def test_from_sc_qc_output(self):
        sc_output = (
            'TYPE : 10\n'
            'BINARY_PATH_NAME : "C:\\Program Files\\PostgreSQL\\18\\bin\\pg_ctl.exe" runservice -N "postgresql-x64-18" -D "D:\\app\\postgresql\\data" -w'
        )
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = sc_output
            assert _detect_data_dir({}) == Path("D:/app/postgresql/data")

    def test_sc_fails_falls_back_to_existing_default(self, tmp_path):
        default_dir = tmp_path / "default_pg"
        default_dir.mkdir()
        with patch("subprocess.run", side_effect=subprocess.CalledProcessError(1, "sc")), \
             patch(f"{_PG}._DEFAULT_DATA_DIR", default_dir):
            assert _detect_data_dir({}) == default_dir

    def test_all_strategies_fail(self, tmp_path):
        nonexistent = tmp_path / "nonexistent"
        with patch("subprocess.run", side_effect=Exception("sc failed")), \
             patch(f"{_PG}._DEFAULT_DATA_DIR", nonexistent):
            with pytest.raises(RuntimeError, match="cannot determine"):
                _detect_data_dir({})

    def test_binary_path_without_D(self):
        sc_output = (
            'BINARY_PATH_NAME : "C:\\pg_ctl.exe" runservice -N "postgresql-x64-18"'
        )
        default_dir = Path("D:/exists_default")
        with patch("subprocess.run") as mock_run, \
             patch(f"{_PG}._DEFAULT_DATA_DIR", default_dir), \
             patch.object(Path, "exists", return_value=True):
            mock_run.return_value.stdout = sc_output
            assert _detect_data_dir({}) == default_dir


class TestLoadConfig:
    def _with_cfg(self, tmp_path, content):
        config_file = tmp_path / "pg_config.toml"
        config_file.write_text(content)
        return patch(f"{_PG}._CFG_PATH", config_file)

    def test_valid_config(self, tmp_path):
        with self._with_cfg(tmp_path,
                            'host = "localhost"\nport = 5432\ndbname = "testdb"\nuser = "u"\npassword = "p"\n'):
            cfg = _load_config()
        assert cfg["host"] == "localhost"
        assert cfg["port"] == 5432
        assert cfg["dbname"] == "testdb"

    def test_missing_file(self, tmp_path):
        with patch(f"{_PG}._CFG_PATH", tmp_path / "nonexistent.toml"):
            with pytest.raises(RuntimeError, match="not found"):
                _load_config()

    def test_missing_required_field(self, tmp_path):
        with self._with_cfg(tmp_path, 'host = "localhost"\nport = 5432\n'):
            with pytest.raises(RuntimeError, match="missing required field"):
                _load_config()

    def test_invalid_toml(self, tmp_path):
        with self._with_cfg(tmp_path, "this is not valid toml {{{"):
            with pytest.raises(Exception):
                _load_config()


# ── 真库集成 smoke（PG 不可达则 skip）────────────────────────────────────


class TestLivePgSmoke:
    def test_is_running_with_live_pg(self):
        try:
            result = is_running()
        except Exception:
            pytest.skip("PG not accessible")
        assert result is True

    def test_connect_and_read_version(self):
        try:
            conn = connect()
        except Exception:
            pytest.skip("PG not accessible")
        try:
            cur = conn.cursor()
            cur.execute("SELECT version()")
            assert "PostgreSQL" in cur.fetchone()[0]
        finally:
            conn.close()


class TestKillStuckPostgres:
    def _kill(self, pid, alive, accepting, tmp_path):
        logger = MagicMock()
        with patch(f"{_PG}._read_pid", return_value=pid), \
             patch(f"{_PG}._pid_is_alive", return_value=alive), \
             patch(f"{_PG}.is_running", return_value=accepting), \
             patch("subprocess.run"):
            kill_stuck_postgres(tmp_path, logger)
        return logger

    def test_no_pid_or_not_alive_or_accepting(self, tmp_path):
        assert self._kill(None, False, False, tmp_path).info.call_count == 0
        assert self._kill(42, False, False, tmp_path).info.call_count == 0
        assert self._kill(42, True, True, tmp_path).info.call_count == 0

    def test_stuck_pid_killed(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("42\n")
        logger = MagicMock()
        with patch(f"{_PG}._read_pid", return_value=42), \
             patch(f"{_PG}._pid_is_alive", side_effect=[True, True, False, False]), \
             patch(f"{_PG}.is_running", return_value=False), \
             patch("subprocess.run"):
            kill_stuck_postgres(tmp_path, logger)
        assert not pid_file.exists()  # kill 后 pid 文件清理
        logger.info.assert_called_once()


class TestDiagnose:
    def test_config_error(self):
        logger = MagicMock()
        with patch(f"{_PG}._load_config", side_effect=RuntimeError("bad config")):
            diagnose(logger)
        assert "config error" in logger.info.call_args[0][0]

    def _diagnose_with(self, tmp_path, *, pid, alive, accepting):
        logger = MagicMock()
        default_dir = tmp_path / "pg_data"
        default_dir.mkdir()
        with patch(f"{_PG}._load_config", return_value=_CFG), \
             patch(f"{_PG}._DEFAULT_DATA_DIR", default_dir), \
             patch(f"{_PG}._read_pid", return_value=pid), \
             patch(f"{_PG}._pid_is_alive", return_value=alive), \
             patch(f"{_PG}.is_running", return_value=accepting):
            diagnose(logger)
        return logger

    def test_pid_alive_but_not_accepting_reports_issue(self, tmp_path):
        logger = self._diagnose_with(tmp_path, pid=42, alive=True, accepting=False)
        assert any("ISSUE" in c[0][0] for c in logger.info.call_args_list)

    def test_no_pid_file_logged(self, tmp_path):
        logger = self._diagnose_with(tmp_path, pid=None, alive=False, accepting=True)
        assert any("no postmaster.pid" in c[0][0] for c in logger.info.call_args_list)

    def test_default_logger(self):
        with patch(f"{_PG}._load_config", side_effect=RuntimeError("bad")):
            diagnose()  # 不应抛

    def test_full_mode_ok_and_corrupt(self, tmp_path):
        logger = MagicMock()
        with patch(f"{_PG}._load_config", return_value=_CFG), \
             patch(f"{_PG}._detect_data_dir", return_value=Path("/fake")), \
             patch(f"{_PG}._read_pid", return_value=None), \
             patch(f"{_PG}.is_running", return_value=True), \
             patch(f"{_PG}.verify_integrity",
                   return_value={"card_raw": "ok", "card_tag": "checksum error",
                                 "card_text": "ok"}) as mock_verify:
            diagnose(logger, full=True)
        mock_verify.assert_called_once()
        assert any("INTEGRITY FAIL" in c[0][0] for c in logger.info.call_args_list)


TABLES = [("card_raw",), ("card_tag",), ("card_text",),
          ("card_counterpart",), ("card_related",)]


class TestVerifyIntegrity:
    def _pg_stack(self, tables, indexes, count_error_at=None):
        """构造 mock PG：表发现/逐表 COUNT/索引发现三段交互。"""
        conn = MagicMock()
        cur = MagicMock()
        cur.fetchall.side_effect = [tables, indexes]
        conn.cursor.return_value = cur
        if count_error_at is not None:
            cur.execute.side_effect = [
                None] + [Exception("checksum verification failed")
                         if t[0] == count_error_at else None for t in tables] + [None]
        cur.fetchone.return_value = (0,)
        return patch(f"{_PG}.connect", return_value=conn), cur

    def test_all_tables_ok(self):
        env, cur = self._pg_stack(TABLES, [])
        with env:
            results = verify_integrity(MagicMock())
        assert results == {t[0]: "ok" for t in TABLES}
        # 1 表发现 + 5 COUNT + 1 索引发现 = 7 次 execute
        assert cur.execute.call_count == 7

    def test_one_table_corrupt(self):
        env, cur = self._pg_stack(TABLES, [], count_error_at="card_tag")
        with env:
            results = verify_integrity(MagicMock())
        assert results["card_raw"] == "ok"
        assert "checksum" in results["card_tag"]
        assert results["card_text"] == "ok"

    def test_connect_failure(self):
        with patch(f"{_PG}.connect", side_effect=Exception("connection refused")):
            results = verify_integrity(MagicMock())
        assert "connection refused" in results["_connect"]


class TestVerifyIndexes:
    """pg-pitfalls §表损坏 vs 索引损坏：amcheck → 自动 REINDEX 的制度化机制。"""

    def test_no_indexes_early_return(self):
        cur, results, logger = MagicMock(), {}, MagicMock()
        with patch(f"{_PG}._discover_indexes", return_value=[]):
            _verify_indexes(cur, results, logger)
        assert results == {}
        assert any("no btree indexes" in c[0][0] for c in logger.info.call_args_list)

    def test_superuser_conn_routes_to_amcheck(self):
        cur, su_cur, results, logger = MagicMock(), MagicMock(), {}, MagicMock()
        su_conn = MagicMock()
        su_conn.cursor.return_value = su_cur
        idx = [("idx_a", "card_raw", ["m_id"])]
        with patch(f"{_PG}._discover_indexes", return_value=idx), \
             patch(f"{_PG}._try_superuser_connect", return_value=su_conn), \
             patch(f"{_PG}._verify_indexes_amcheck") as mock_amcheck:
            _verify_indexes(cur, results, logger)
        mock_amcheck.assert_called_once_with(su_cur, idx, results, logger)
        su_conn.close.assert_called_once()
        cur.execute.assert_not_called()  # seqscan 路径未走

    def test_seqscan_probe_failure_triggers_reindex(self):
        """superuser 不可用 → seqscan 探测；探测失败 → REINDEX 并记录 repaired。"""
        cur, results, logger = MagicMock(), {}, MagicMock()
        idx = [("idx_bad", "card_raw", ["m_id"])]
        cur.execute.side_effect = [None, Exception("invalid page in block 3"), None, None]
        with patch(f"{_PG}._discover_indexes", return_value=idx), \
             patch(f"{_PG}._try_superuser_connect", return_value=None), \
             patch(f"{_PG}._condense_partition_results"):
            _verify_indexes(cur, results, logger)
        executed = [str(c.args[0]) for c in cur.execute.call_args_list]
        assert any("REINDEX INDEX" in s for s in executed)
        assert "repaired: invalid page" in results["idx:idx_bad"]
        # 探测前后 enable_seqscan 开关恢复
        assert cur.execute.call_args_list[0].args[0] == "SET enable_seqscan = OFF"
        assert cur.execute.call_args_list[-1].args[0] == "SET enable_seqscan = ON"


class TestConnectInternal:
    def test_connect_passes_params_and_default_timeout(self):
        with patch("psycopg2.connect") as mock_connect:
            _connect(_CFG, connect_timeout=5)
            _connect(_CFG)
        first, second = mock_connect.call_args_list
        assert first.kwargs["connect_timeout"] == 5
        assert first.kwargs["host"] == "h"
        assert second.kwargs["connect_timeout"] == 3


class TestEnsureRunning:
    def _ensure(self, tmp_path, *, running_states, with_pg_ctl=True, pid=None,
                pid_alive=False):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        if with_pg_ctl:
            pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
            pg_ctl.parent.mkdir(parents=True, exist_ok=True)
            pg_ctl.touch()
        with patch(f"{_PG}.is_running", side_effect=running_states), \
             patch(f"{_PG}._load_config", return_value=_CFG), \
             patch(f"{_PG}._detect_data_dir", return_value=data_dir), \
             patch(f"{_PG}.cleanup_stale_pid", return_value=False), \
             patch(f"{_PG}._read_pid", return_value=pid), \
             patch(f"{_PG}._pid_is_alive", return_value=pid_alive), \
             patch("subprocess.run") as mock_run, \
             patch(f"{_PG}.time.sleep"):
            ensure_running(logger)
        return logger, mock_run

    def test_already_running_noop(self):
        logger = MagicMock()
        with patch(f"{_PG}.is_running", return_value=True):
            ensure_running(logger)

    def test_pg_ctl_start_success_clean_env(self, tmp_path):
        _, mock_run = self._ensure(tmp_path, running_states=[False, True])
        pg_ctl_calls = [c for c in mock_run.call_args_list if "start" in str(c)]
        assert len(pg_ctl_calls) == 1
        call_env = pg_ctl_calls[0].kwargs["env"]
        assert "SystemRoot" in call_env and "PATH" in call_env

    def test_pg_ctl_fails_service_fallback(self, tmp_path):
        _, mock_run = self._ensure(tmp_path, running_states=[False, False, True])
        calls = [str(c) for c in mock_run.call_args_list]
        assert any("pg_ctl" in c for c in calls)

    def test_pg_ctl_missing_service_fallback(self, tmp_path):
        _, mock_run = self._ensure(tmp_path, running_states=[False, True],
                                   with_pg_ctl=False)
        net_calls = [c for c in mock_run.call_args_list if "net" in str(c)]
        assert len(net_calls) == 1

    def test_pid_alive_but_not_accepting_raises(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        with patch(f"{_PG}.is_running", return_value=False), \
             patch(f"{_PG}._load_config", return_value=_CFG), \
             patch(f"{_PG}._detect_data_dir", return_value=data_dir), \
             patch(f"{_PG}.cleanup_stale_pid", return_value=False), \
             patch(f"{_PG}._read_pid", return_value=42), \
             patch(f"{_PG}._pid_is_alive", return_value=True):
            with pytest.raises(RuntimeError, match="alive but not accepting"):
                ensure_running(logger)

    def test_poll_timeout_raises(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
        pg_ctl.parent.mkdir(parents=True, exist_ok=True)
        pg_ctl.touch()
        with patch(f"{_PG}.is_running", side_effect=[False] * 32), \
             patch(f"{_PG}._load_config", return_value=_CFG), \
             patch(f"{_PG}._detect_data_dir", return_value=data_dir), \
             patch(f"{_PG}.cleanup_stale_pid", return_value=False), \
             patch(f"{_PG}._read_pid", return_value=None), \
             patch("subprocess.run"), \
             patch(f"{_PG}.time.sleep"):
            with pytest.raises(RuntimeError, match="did not become ready"):
                ensure_running(logger)

    def test_cleanup_stale_pid_called_with_data_dir(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
        pg_ctl.parent.mkdir(parents=True, exist_ok=True)
        pg_ctl.touch()
        with patch(f"{_PG}.is_running", side_effect=[False, True]), \
             patch(f"{_PG}._load_config", return_value=_CFG), \
             patch(f"{_PG}._detect_data_dir", return_value=data_dir), \
             patch(f"{_PG}.cleanup_stale_pid") as mock_cleanup, \
             patch(f"{_PG}._read_pid", return_value=None), \
             patch("subprocess.run"), \
             patch(f"{_PG}.time.sleep"):
            ensure_running(logger)
        mock_cleanup.assert_called_once_with(data_dir, logger)


class TestGetPgConnectionWithRetry:
    def test_ensure_then_connect(self):
        logger = MagicMock()
        conn = MagicMock()
        with patch(f"{_PG}.ensure_running") as mock_ensure, \
             patch(f"{_PG}.connect", return_value=conn) as mock_connect:
            result = get_pg_connection_with_retry(logger)
        mock_ensure.assert_called_once_with(logger)
        mock_connect.assert_called_once()
        assert result is conn


class TestRegisterTypes:
    def _fake_caster(self, fields):
        LocaleText = namedtuple("LocaleText", fields)
        caster = MagicMock()
        caster.type = LocaleText
        return LocaleText, caster

    def test_first_call_registers_and_returns_type(self):
        LocaleText, caster = self._fake_caster(["enUS", "zhCN"])
        with patch(f"{_PG}._register_composite", return_value=caster) as mock_reg:
            result = register_types(MagicMock())
        args, kwargs = mock_reg.call_args
        assert args[0] == "locale_text"
        assert kwargs.get("globally") is True
        assert result is LocaleText

    def test_called_with_explicit_connection(self):
        _, caster = self._fake_caster(["enUS"])
        conn = MagicMock(name="pg_connection")
        with patch(f"{_PG}._register_composite", return_value=caster) as mock_reg:
            register_types(conn)
        called_conn = mock_reg.call_args.args[1] if len(mock_reg.call_args.args) > 1 \
            else mock_reg.call_args.kwargs.get("conn_or_curs")
        assert called_conn is conn

    def test_second_call_returns_same_type_via_psql_global_cache(self):
        """同进程二次调用返回同一类型——去重由 psycopg2 globally=True 内部
        保证（本模块每次都透传 _register_composite），断言两调同一 type。"""
        LocaleText, caster = self._fake_caster(["enUS", "zhCN"])
        with patch(f"{_PG}._register_composite", return_value=caster) as mock_reg:
            result1 = register_types(MagicMock())
            result2 = register_types(MagicMock())
        assert result1 is LocaleText is result2
        assert mock_reg.call_count == 2

    def test_locale_text_fields_match_locales_and_constructible(self):
        """返回类型 = 14 locale namedtuple，可构造 INSERT 用实例。"""
        from src.infra.locale_text import LOCALES
        LocaleText, caster = self._fake_caster(LOCALES)
        with patch(f"{_PG}._register_composite", return_value=caster):
            result = register_types(MagicMock())
        assert sorted(result._fields) == sorted(LOCALES)
        values = {loc: "" for loc in LOCALES}
        values.update(enUS="Hello", zhCN="你好")
        instance = result(**values)
        assert instance.enUS == "Hello"
        assert instance.zhCN == "你好"

    # ── 真库集成 smoke ──────────────────────────────────────

    def test_real_pg_registers_and_reads_locale_text(self):
        try:
            conn = connect()
        except Exception:
            pytest.skip("PG not accessible")
        try:
            LocaleText = register_types(conn)
            assert "zhCN" in LocaleText._fields and "enUS" in LocaleText._fields
            cur = conn.cursor()
            cur.execute(
                "SELECT m_name FROM card_asset_data WHERE m_name IS NOT NULL LIMIT 1")
            row = cur.fetchone()
            assert row is not None and hasattr(row[0], "zhCN")
        finally:
            conn.close()
