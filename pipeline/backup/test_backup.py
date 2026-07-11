"""Tests for backup pipeline step."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.paths import paths
from src.infra.product_db import product_db
from src.pipeline.backup.main import (
    get_version_name,
    read_state,
    write_state,
)


@pytest.fixture
def tracker():
    import logging
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    t = ErrorTracker(logger)
    t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
    return t


class _Fatal(Exception):
    pass


class TestGetVersionName:
    def test_returns_string(self, tracker):
        with patch.object(product_db, "read_version_str", return_value="1.0"):
            result = get_version_name(tracker)
        assert result == "1.0"

    def test_fatal_when_error(self, tracker):
        with patch.object(product_db, "read_version_str",
                          return_value=product_db._err("fail")):
            with pytest.raises(_Fatal):
                get_version_name(tracker)


class TestReadState:
    def test_returns_none_when_file_missing(self, tmp_path, tracker):
        with patch.object(paths, "root", return_value=tmp_path):
            result = read_state(tracker)
        assert result is None

    def test_reads_valid_toml(self, tmp_path, tracker):
        d = tmp_path / "backups"
        d.mkdir(parents=True)
        (d / ".last_backup.toml").write_text(
            'version_name = "1.0"\nbackup_hash = "abc"\n', encoding="utf-8")
        with patch.object(paths, "root", return_value=tmp_path):
            result = read_state(tracker)
        assert result == {"version_name": "1.0", "backup_hash": "abc"}

    def test_returns_none_on_corrupt_file(self, tmp_path, tracker):
        d = tmp_path / "backups"
        d.mkdir(parents=True)
        (d / ".last_backup.toml").write_text("not valid toml {{{", encoding="utf-8")
        with patch.object(paths, "root", return_value=tmp_path):
            result = read_state(tracker)
        assert result is None


class TestWriteState:
    def test_writes_toml_file(self, tmp_path, tracker):
        with patch.object(paths, "root", return_value=tmp_path):
            write_state("1.0", "abc", tracker)
        content = (tmp_path / "backups" / ".last_backup.toml").read_text("utf-8")
        assert 'version_name = "1.0"' in content
        assert 'backup_hash = "abc"' in content
