"""Tests for version pipeline step."""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src.infra.logging import ErrorTracker
from src.infra.product_db import product_db
from src.infra.core_hash import core_hash
from src.pipeline.version.main import (
    step_get_version_name,
    step_compute_core_hash,
    step_upsert,
)

_version_mod = sys.modules["src.pipeline.version.main"]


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
            result = step_get_version_name(tracker)
        assert result == "1.0"

    def test_fatal_when_error(self, tracker):
        with patch.object(product_db, "read_version_str", return_value=product_db._err("fail")):
            with pytest.raises(_Fatal):
                step_get_version_name(tracker)


class TestComputeCoreHash:
    def test_returns_hash(self, tracker):
        with patch.object(core_hash, "compute", return_value="abc123def"):
            result = step_compute_core_hash(tracker)
        assert result == "abc123def"

    def test_fatal_when_error(self, tracker):
        with patch.object(core_hash, "compute", return_value=core_hash._err("fail")):
            with pytest.raises(_Fatal):
                step_compute_core_hash(tracker)


class TestUpsert:
    def test_inserts_new_version(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [
            None, (42,),
        ]
        result = step_upsert(conn, "1.0", "abc", tracker)
        assert result == 42
        conn.commit.assert_called()

    def test_returns_existing_id(self, tracker):
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value.fetchone.return_value = (7,)
        result = step_upsert(conn, "1.0", "abc", tracker)
        assert result == 7
