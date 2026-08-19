import logging
import subprocess
from collections import namedtuple
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.infra.pg import (
    _CFG_PATH,
    _connect,
    _detect_data_dir,
    _load_config,
    _pid_is_alive,
    _read_pid,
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


# ── _read_pid ──────────────────────────────────────────────


class TestReadPid:
    def test_valid_pid(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("1234\n/other/data\n")
        assert _read_pid(tmp_path) == 1234

    def test_missing_file(self, tmp_path):
        assert _read_pid(tmp_path) is None

    def test_empty_file(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("")
        assert _read_pid(tmp_path) is None

    def test_non_numeric_first_line(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("not_a_pid\nother")
        assert _read_pid(tmp_path) is None

    def test_first_line_whitespace_only(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("   \nother")
        assert _read_pid(tmp_path) is None


# ── _pid_is_alive ──────────────────────────────────────────


class TestPidIsAlive:
    def test_alive(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = "postgres.exe  1234  Console  ..."
            assert _pid_is_alive(1234) is True

    def test_dead(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = "INFO: No tasks are running."
            assert _pid_is_alive(5678) is False

    def test_subprocess_error(self):
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 5)):
            assert _pid_is_alive(1234) is False

    def test_empty_stdout(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = ""
            assert _pid_is_alive(1234) is False


# ── cleanup_stale_pid ──────────────────────────────────────


class TestCleanupStalePid:
    def test_no_pid_file(self, tmp_path):
        logger = MagicMock()
        result = cleanup_stale_pid(tmp_path, logger)
        assert result is False
        logger.info.assert_not_called()

    def test_pid_alive_no_cleanup(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("1234\n")
        logger = MagicMock()

        with patch("src.infra.pg._pid_is_alive", return_value=True):
            result = cleanup_stale_pid(tmp_path, logger)
        assert result is False
        assert pid_file.exists()

    def test_pid_dead_cleanup(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("1234\n")
        logger = MagicMock()

        with patch("src.infra.pg._pid_is_alive", return_value=False):
            result = cleanup_stale_pid(tmp_path, logger)
        assert result is True
        assert not pid_file.exists()
        logger.info.assert_called_once()


# ── _detect_data_dir ───────────────────────────────────────


class TestDetectDataDir:
    def test_explicit_data_dir_in_config(self):
        cfg = {"data_dir": "C:/custom/pg/data"}
        result = _detect_data_dir(cfg)
        assert result == Path("C:/custom/pg/data")

    def test_from_sc_qc_output(self):
        cfg = {}
        sc_output = (
            'TYPE : 10\n'
            'BINARY_PATH_NAME : "C:\\Program Files\\PostgreSQL\\18\\bin\\pg_ctl.exe" runservice -N "postgresql-x64-18" -D "D:\\app\\postgresql\\data" -w'
        )
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = sc_output
            result = _detect_data_dir(cfg)
        assert result == Path("D:/app/postgresql/data")

    def test_sc_fails_falls_back_to_default(self, monkeypatch, tmp_path):
        cfg = {}
        default_dir = tmp_path / "default_pg"
        default_dir.mkdir()

        with patch("subprocess.run", side_effect=subprocess.CalledProcessError(1, "sc")):
            with patch("src.infra.pg._DEFAULT_DATA_DIR", default_dir):
                result = _detect_data_dir(cfg)
        assert result == default_dir

    def test_all_strategies_fail(self, monkeypatch, tmp_path):
        cfg = {}
        nonexistent = tmp_path / "nonexistent"

        with patch("subprocess.run", side_effect=Exception("sc failed")):
            with patch("src.infra.pg._DEFAULT_DATA_DIR", nonexistent):
                with pytest.raises(RuntimeError, match="cannot determine"):
                    _detect_data_dir(cfg)

    def test_binary_path_without_D(self):
        cfg = {}
        sc_output = (
            'BINARY_PATH_NAME : "C:\\pg_ctl.exe" runservice -N "postgresql-x64-18"'
        )
        default_dir = Path("D:/exists_default")
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.stdout = sc_output
            with patch("src.infra.pg._DEFAULT_DATA_DIR", default_dir):
                with patch.object(Path, "exists", return_value=True):
                    result = _detect_data_dir(cfg)
        assert result == default_dir


# ── _load_config ───────────────────────────────────────────


class TestLoadConfig:
    def test_valid_config(self, monkeypatch, tmp_path):
        config_file = tmp_path / "pg_config.toml"
        config_file.write_text(
            'host = "localhost"\nport = 5432\ndbname = "testdb"\nuser = "u"\npassword = "p"\n'
        )
        monkeypatch.setattr("src.infra.pg._CFG_PATH", config_file)
        cfg = _load_config()
        assert cfg["host"] == "localhost"
        assert cfg["port"] == 5432
        assert cfg["dbname"] == "testdb"

    def test_missing_file(self, monkeypatch, tmp_path):
        nonexistent = tmp_path / "nonexistent.toml"
        monkeypatch.setattr("src.infra.pg._CFG_PATH", nonexistent)
        with pytest.raises(RuntimeError, match="not found"):
            _load_config()

    def test_missing_required_field(self, monkeypatch, tmp_path):
        config_file = tmp_path / "pg_config.toml"
        config_file.write_text('host = "localhost"\nport = 5432\n')
        monkeypatch.setattr("src.infra.pg._CFG_PATH", config_file)
        with pytest.raises(RuntimeError, match="missing required field"):
            _load_config()

    def test_invalid_toml(self, monkeypatch, tmp_path):
        config_file = tmp_path / "pg_config.toml"
        config_file.write_text("this is not valid toml {{{")
        monkeypatch.setattr("src.infra.pg._CFG_PATH", config_file)
        with pytest.raises(Exception):
            _load_config()


# ── is_running / connect ───────────────────────────────────


class TestIsRunning:
    """Integration: needs real PG running."""

    def test_is_running_with_live_pg(self):
        try:
            result = is_running()
        except Exception:
            pytest.skip("PG not accessible")
        assert result is True


class TestConnect:
    """Integration: needs real PG running."""

    def test_connect_and_close(self):
        try:
            conn = connect()
        except Exception:
            pytest.skip("PG not accessible")
        assert conn is not None
        conn.close()

    def test_connect_reads_version(self):
        try:
            conn = connect()
        except Exception:
            pytest.skip("PG not accessible")
        cur = conn.cursor()
        cur.execute("SELECT version()")
        row = cur.fetchone()
        assert "PostgreSQL" in row[0]
        conn.close()


# ── kill_stuck_postgres ────────────────────────────────────


class TestKillStuckPostgres:
    def test_no_pid_file(self, tmp_path):
        logger = MagicMock()
        with patch("src.infra.pg._read_pid", return_value=None):
            kill_stuck_postgres(tmp_path, logger)
        logger.info.assert_not_called()

    def test_pid_not_alive(self, tmp_path):
        logger = MagicMock()
        with patch("src.infra.pg._read_pid", return_value=42):
            with patch("src.infra.pg._pid_is_alive", return_value=False):
                kill_stuck_postgres(tmp_path, logger)
        # Should return early without killing
        logger.info.assert_not_called()

    def test_pid_alive_but_pg_accepting(self, tmp_path):
        logger = MagicMock()
        with patch("src.infra.pg._read_pid", return_value=42):
            with patch("src.infra.pg._pid_is_alive", return_value=True):
                with patch("src.infra.pg.is_running", return_value=True):
                    kill_stuck_postgres(tmp_path, logger)
        logger.info.assert_not_called()

    def test_stuck_pid_killed(self, tmp_path):
        pid_file = tmp_path / "postmaster.pid"
        pid_file.write_text("42\n")
        logger = MagicMock()

        with patch("src.infra.pg._read_pid", return_value=42):
            with patch("src.infra.pg._pid_is_alive", side_effect=[True, True, False, False]):
                with patch("src.infra.pg.is_running", return_value=False):
                    with patch("subprocess.run"):
                        kill_stuck_postgres(tmp_path, logger)
        # After kill, pid file should be cleaned
        assert not pid_file.exists()
        logger.info.assert_called_once()


# ── diagnose ───────────────────────────────────────────────


class TestDiagnose:
    def test_config_error(self):
        logger = MagicMock()
        with patch("src.infra.pg._load_config", side_effect=RuntimeError("bad config")):
            diagnose(logger)
        logger.info.assert_called_once()
        assert "config error" in logger.info.call_args[0][0]

    def test_pid_alive_but_not_accepting(self, tmp_path):
        logger = MagicMock()
        default_dir = tmp_path / "pg_data"
        default_dir.mkdir()

        with patch("src.infra.pg._load_config", return_value={"host": "h", "port": 1, "dbname": "d", "user": "u", "password": "p"}):
            with patch("src.infra.pg._DEFAULT_DATA_DIR", default_dir):
                with patch("src.infra.pg._read_pid", return_value=42):
                    with patch("src.infra.pg._pid_is_alive", return_value=True):
                        with patch("src.infra.pg.is_running", return_value=False):
                            diagnose(logger)
        issue_logged = any("ISSUE" in call[0][0] for call in logger.info.call_args_list)
        assert issue_logged

    def test_no_pid_file(self, tmp_path):
        logger = MagicMock()
        default_dir = tmp_path / "pg_data"
        default_dir.mkdir()

        with patch("src.infra.pg._load_config", return_value={"host": "h", "port": 1, "dbname": "d", "user": "u", "password": "p"}):
            with patch("src.infra.pg._DEFAULT_DATA_DIR", default_dir):
                with patch("src.infra.pg._read_pid", return_value=None):
                    with patch("src.infra.pg.is_running", return_value=True):
                        diagnose(logger)
        no_pid_logged = any("no postmaster.pid" in call[0][0] for call in logger.info.call_args_list)
        assert no_pid_logged

    def test_default_logger(self):
        with patch("src.infra.pg._load_config", side_effect=RuntimeError("bad")):
            diagnose()

    def test_full_mode_calls_verify_integrity(self):
        logger = MagicMock()
        with patch("src.infra.pg._load_config", return_value={"host": "h", "port": 1, "dbname": "d", "user": "u", "password": "p"}):
            with patch("src.infra.pg._detect_data_dir", return_value=Path("/fake")):
                with patch("src.infra.pg._read_pid", return_value=None):
                    with patch("src.infra.pg.is_running", return_value=True):
                        with patch("src.infra.pg.verify_integrity", return_value={"card_raw": "ok"}) as mock_verify:
                            diagnose(logger, full=True)
        mock_verify.assert_called_once()
        assert any("integrity" in call[0][0] for call in logger.info.call_args_list)

    def test_full_mode_reports_corruption(self):
        logger = MagicMock()
        with patch("src.infra.pg._load_config", return_value={"host": "h", "port": 1, "dbname": "d", "user": "u", "password": "p"}):
            with patch("src.infra.pg._detect_data_dir", return_value=Path("/fake")):
                with patch("src.infra.pg._read_pid", return_value=None):
                    with patch("src.infra.pg.is_running", return_value=True):
                        with patch("src.infra.pg.verify_integrity", return_value={"card_raw": "ok", "card_tag": "checksum error", "card_text": "ok"}):
                            diagnose(logger, full=True)
        assert any("INTEGRITY FAIL" in call[0][0] for call in logger.info.call_args_list)


# ── verify_integrity ───────────────────────────────────────


TABLES = [("card_raw",), ("card_tag",), ("card_text",), ("card_counterpart",), ("card_related",)]


class TestVerifyIntegrity:
    def test_all_tables_ok(self):
        logger = MagicMock()
        with patch("src.infra.pg.connect") as mock_connect:
            mock_conn = MagicMock()
            mock_cur = MagicMock()
            mock_cur.fetchall.side_effect = [TABLES, []]  # tables → indexes
            mock_cur.fetchone.return_value = (1234,)
            mock_conn.cursor.return_value = mock_cur
            mock_connect.return_value = mock_conn
            results = verify_integrity(logger)
        assert results == {"card_raw": "ok", "card_tag": "ok", "card_text": "ok", "card_counterpart": "ok", "card_related": "ok"}
        # 1 discover tables + 5 COUNT + 1 discover indexes = 7
        assert mock_cur.execute.call_count == 7

    def test_one_table_corrupt(self):
        logger = MagicMock()
        with patch("src.infra.pg.connect") as mock_connect:
            mock_conn = MagicMock()
            mock_cur = MagicMock()
            mock_cur.fetchall.side_effect = [TABLES, []]  # tables → indexes
            # side_effect: discover tables + COUNT(card_raw) + COUNT(card_tag)=corrupt
            #            + COUNT(card_text) + COUNT(card_counterpart) + COUNT(card_related)
            #            + discover indexes
            mock_cur.execute.side_effect = [None, None, Exception("checksum verification failed"),
                                            None, None, None, None]
            mock_cur.fetchone.return_value = (0,)
            mock_conn.cursor.return_value = mock_cur
            mock_connect.return_value = mock_conn
            results = verify_integrity(logger)
        assert results["card_raw"] == "ok"
        assert "checksum" in results["card_tag"]
        assert results["card_text"] == "ok"
        assert results["card_counterpart"] == "ok"
        assert results["card_related"] == "ok"

    def test_connect_failure(self):
        logger = MagicMock()
        with patch("src.infra.pg.connect", side_effect=Exception("connection refused")):
            results = verify_integrity(logger)
        assert "_connect" in results
        assert "connection refused" in results["_connect"]

    # test_integration_live_pg removed — it was a database health check,
    # not a code test.  verify_integrity() is tested via the mock tests above.


# ── _connect ───────────────────────────────────────────────


class TestConnectInternal:
    def test_connect_passes_params(self):
        cfg = {"host": "h", "port": 5432, "dbname": "d", "user": "u", "password": "p"}
        with patch("psycopg2.connect") as mock_connect:
            _connect(cfg, connect_timeout=5)
        call_kwargs = mock_connect.call_args.kwargs
        assert call_kwargs["host"] == "h"
        assert call_kwargs["port"] == 5432
        assert call_kwargs["dbname"] == "d"
        assert call_kwargs["connect_timeout"] == 5

    def test_connect_default_timeout(self):
        cfg = {"host": "h", "port": 5432, "dbname": "d", "user": "u", "password": "p"}
        with patch("psycopg2.connect") as mock_connect:
            _connect(cfg)
        assert mock_connect.call_args.kwargs["connect_timeout"] == 3


# ── ensure_running ─────────────────────────────────────────


class TestEnsureRunning:
    CFG = {"host": "h", "port": 5432, "dbname": "d", "user": "u", "password": "p"}

    def test_already_running(self):
        logger = MagicMock()
        with patch("src.infra.pg.is_running", return_value=True):
            ensure_running(logger)
        # no data_dir logged, no cleanup, no pg_ctl

    def test_pg_ctl_start_success(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
        pg_ctl.parent.mkdir(parents=True)
        pg_ctl.touch()

        with patch("src.infra.pg.is_running", side_effect=[False, True]):
            with patch("src.infra.pg._load_config", return_value=self.CFG):
                with patch("src.infra.pg._detect_data_dir", return_value=data_dir):
                    with patch("src.infra.pg.cleanup_stale_pid", return_value=False):
                        with patch("src.infra.pg._read_pid", return_value=None):
                            with patch("subprocess.run") as mock_run:
                                with patch("src.infra.pg.time.sleep"):
                                    ensure_running(logger)

        # Verify pg_ctl was called with clean env
        pg_ctl_calls = [c for c in mock_run.call_args_list if "start" in str(c)]
        assert len(pg_ctl_calls) == 1
        call_env = pg_ctl_calls[0].kwargs["env"]
        assert "SystemRoot" in call_env
        assert "PATH" in call_env

    def test_pg_ctl_fails_service_fallback(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
        pg_ctl.parent.mkdir(parents=True)
        pg_ctl.touch()

        with patch("src.infra.pg.is_running", side_effect=[False, False, True]):
            with patch("src.infra.pg._load_config", return_value=self.CFG):
                with patch("src.infra.pg._detect_data_dir", return_value=data_dir):
                    with patch("src.infra.pg.cleanup_stale_pid", return_value=False):
                        with patch("src.infra.pg._read_pid", return_value=None):
                            with patch("subprocess.run") as mock_run:
                                with patch("src.infra.pg.time.sleep"):
                                    ensure_running(logger)

        # pg_ctl called (failed → started=False) then service fallback
        calls = [str(c) for c in mock_run.call_args_list]
        assert any("pg_ctl" in c for c in calls)

    def test_pg_ctl_not_found_service_fallback(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        # Don't create pg_ctl.exe

        with patch("src.infra.pg.is_running", side_effect=[False, True]):
            with patch("src.infra.pg._load_config", return_value=self.CFG):
                with patch("src.infra.pg._detect_data_dir", return_value=data_dir):
                    with patch("src.infra.pg.cleanup_stale_pid", return_value=False):
                        with patch("src.infra.pg._read_pid", return_value=None):
                            with patch("subprocess.run") as mock_run:
                                with patch("src.infra.pg.time.sleep"):
                                    ensure_running(logger)

        # Only net start was called, not pg_ctl
        net_calls = [c for c in mock_run.call_args_list if "net" in str(c)]
        assert len(net_calls) == 1

    def test_pid_alive_but_not_accepting(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()

        with patch("src.infra.pg.is_running", return_value=False):
            with patch("src.infra.pg._load_config", return_value=self.CFG):
                with patch("src.infra.pg._detect_data_dir", return_value=data_dir):
                    with patch("src.infra.pg.cleanup_stale_pid", return_value=False):
                        with patch("src.infra.pg._read_pid", return_value=42):
                            with patch("src.infra.pg._pid_is_alive", return_value=True):
                                with pytest.raises(RuntimeError, match="alive but not accepting"):
                                    ensure_running(logger)

    def test_poll_timeout_raises(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
        pg_ctl.parent.mkdir(parents=True)
        pg_ctl.touch()

        # is_running stays False through polling
        running_states = [False] + [False] * 31  # initial + 30 polls

        with patch("src.infra.pg.is_running", side_effect=running_states):
            with patch("src.infra.pg._load_config", return_value=self.CFG):
                with patch("src.infra.pg._detect_data_dir", return_value=data_dir):
                    with patch("src.infra.pg.cleanup_stale_pid", return_value=False):
                        with patch("src.infra.pg._read_pid", return_value=None):
                            with patch("subprocess.run"):
                                with patch("src.infra.pg.time.sleep"):
                                    with pytest.raises(RuntimeError, match="did not become ready"):
                                        ensure_running(logger)

    def test_cleanup_stale_pid_called(self, tmp_path):
        logger = MagicMock()
        data_dir = tmp_path / "pgdata"
        data_dir.mkdir()
        pg_ctl = data_dir.parent / "bin" / "pg_ctl.exe"
        pg_ctl.parent.mkdir(parents=True)
        pg_ctl.touch()

        with patch("src.infra.pg.is_running", side_effect=[False, True]):
            with patch("src.infra.pg._load_config", return_value=self.CFG):
                with patch("src.infra.pg._detect_data_dir", return_value=data_dir):
                    with patch("src.infra.pg.cleanup_stale_pid") as mock_cleanup:
                        with patch("src.infra.pg._read_pid", return_value=None):
                            with patch("subprocess.run"):
                                with patch("src.infra.pg.time.sleep"):
                                    ensure_running(logger)
        mock_cleanup.assert_called_once_with(data_dir, logger)


# ── get_pg_connection_with_retry ────────────────────────────


class TestGetPgConnectionWithRetry:
    def test_calls_ensure_running_then_connect(self):
        logger = MagicMock()
        with patch("src.infra.pg.ensure_running") as mock_ensure:
            with patch("src.infra.pg.connect") as mock_connect:
                mock_conn = MagicMock()
                mock_connect.return_value = mock_conn
                result = get_pg_connection_with_retry(logger)
        mock_ensure.assert_called_once_with(logger)
        mock_connect.assert_called_once()
        assert result is mock_conn


# ── register_types ───────────────────────────────────────────


class TestRegisterTypes:
    def test_first_call_registers_and_returns_type(self):
        """First call queries PG catalog, creates CompositeCaster, returns namedtuple class."""
        LocaleText = namedtuple("LocaleText", ["enUS", "zhCN"])

        fake_caster = MagicMock()
        fake_caster.type = LocaleText

        with patch("src.infra.pg._register_composite", return_value=fake_caster) as mock_reg:
            result = register_types(MagicMock())

        mock_reg.assert_called_once()
        args, kwargs = mock_reg.call_args
        assert args[0] == "locale_text"
        assert kwargs.get("globally") is True
        assert result is LocaleText

    def test_called_with_explicit_connection(self):
        """Passes the caller's connection object through."""
        LocaleText = namedtuple("LocaleText", ["enUS"])
        fake_caster = MagicMock()
        fake_caster.type = LocaleText
        conn = MagicMock(name="pg_connection")

        with patch("src.infra.pg._register_composite", return_value=fake_caster) as mock_reg:
            register_types(conn)

        called_conn = mock_reg.call_args.args[1] if len(mock_reg.call_args.args) > 1 else mock_reg.call_args.kwargs.get("conn_or_curs")
        assert called_conn is conn

    def test_idempotent_second_call(self):
        """Second call in same process returns the same type (psycopg2 global cache)."""
        LocaleText = namedtuple("LocaleText", ["enUS", "zhCN"])
        fake_caster = MagicMock()
        fake_caster.type = LocaleText

        with patch("src.infra.pg._register_composite", return_value=fake_caster) as mock_reg:
            result1 = register_types(MagicMock())
            result2 = register_types(MagicMock())

        assert result1 is LocaleText
        assert result2 is LocaleText
        # Both calls go through to psycopg2 — it's psycopg2's job to skip
        # re-registration internally when globally=True
        assert mock_reg.call_count == 2

    def test_locale_text_fields_match_locales_list(self):
        """The returned namedtuple has exactly the 14 locale fields."""
        from src.infra.locale_text import LOCALES

        LocaleText = namedtuple("LocaleText", LOCALES)
        fake_caster = MagicMock()
        fake_caster.type = LocaleText

        with patch("src.infra.pg._register_composite", return_value=fake_caster):
            result = register_types(MagicMock())

        assert sorted(result._fields) == sorted(LOCALES)

    def test_can_construct_instance(self):
        """Returned type can be used to construct a locale_text tuple for INSERT."""
        from src.infra.locale_text import LOCALES

        LocaleText = namedtuple("LocaleText", LOCALES)
        fake_caster = MagicMock()
        fake_caster.type = LocaleText

        with patch("src.infra.pg._register_composite", return_value=fake_caster):
            result = register_types(MagicMock())

        instance = result(enUS="Hello", zhCN="你好", esES="Hola",
                          deDE="", esMX="", frFR="", itIT="",
                          jaJP="", koKR="", plPL="", ptBR="",
                          ruRU="", thTH="", zhTW="")
        assert instance.enUS == "Hello"
        assert instance.zhCN == "你好"

    # ── Integration tests ────────────────────────────────────

    def test_real_pg_registers_locale_text(self):
        """Smoke test: register against real PG and read a locale_text column."""
        try:
            conn = connect()
        except Exception:
            pytest.skip("PG not accessible")

        try:
            LocaleText = register_types(conn)
            # Verify we got a type with the expected fields
            assert hasattr(LocaleText, "_fields")
            assert "zhCN" in LocaleText._fields
            assert "enUS" in LocaleText._fields
        finally:
            conn.close()

    def test_real_pg_read_locale_text_as_namedtuple(self):
        """After registration, SELECT m_name returns a namedtuple (not a raw string)."""
        try:
            conn = connect()
        except Exception:
            pytest.skip("PG not accessible")

        try:
            LocaleText = register_types(conn)
            cur = conn.cursor()
            # Select the composite column directly to verify psycopg2 deserialization
            cur.execute("SELECT m_name FROM card_asset_data WHERE m_name IS NOT NULL LIMIT 1")
            row = cur.fetchone()
            assert row is not None
            # Without register_types(), this would be a string like "(Fireball,...)"
            # With registration, it's a namedtuple
            assert hasattr(row[0], "zhCN")
            assert hasattr(row[0], "enUS")
        finally:
            conn.close()
