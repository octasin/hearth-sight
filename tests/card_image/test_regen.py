"""Tests for card_image regeneration queue operations and helpers.

Strategy: ``read_queue`` / ``clear_queue`` / ``delete_queue`` operate on
``QUEUE_PATH`` which resolves to ``artifacts/card_images/regeneration_queue.toml``.
An autouse fixture patches ``QUEUE_PATH`` to a ``tmp_path`` file so tests never
touch the real artifacts directory.  ``_get_current_version`` takes a mock
connection and tracker, following the same pattern used in existing card_image tests.
"""

import tomllib
from unittest.mock import MagicMock, patch

import pytest

import src.card_image.regen as _regen_mod
from src.card_image.regen import (
    _get_current_version,
    clear_queue,
    delete_queue,
    read_queue,
)


# ── Fixtures ──────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _patch_queue_path(tmp_path):
    """Redirect QUEUE_PATH to a temp file for every test."""
    queue_file = tmp_path / "regeneration_queue.toml"
    with patch.object(_regen_mod, "QUEUE_PATH", queue_file):
        yield


# ── read_queue ────────────────────────────────────────────────────

class TestReadQueue:
    """Tests for read_queue() — reading dbf_ids from the regeneration queue file."""

    def test_valid_queue_with_ids(self, tmp_path):
        """TOML with ids returns a set of those ids."""
        queue = tmp_path / "regeneration_queue.toml"
        queue.write_text("ids = [100, 200, 300]", encoding="utf-8")

        result = read_queue()
        assert result == {100, 200, 300}

    def test_empty_ids_list(self, tmp_path):
        """TOML with empty ids list returns empty set."""
        queue = tmp_path / "regeneration_queue.toml"
        queue.write_text("ids = []", encoding="utf-8")

        result = read_queue()
        assert result == set()

    def test_file_not_found(self):
        """Missing file returns empty set."""
        result = read_queue()
        assert result == set()

    def test_corrupted_toml(self, tmp_path):
        """Invalid TOML returns empty set."""
        queue = tmp_path / "regeneration_queue.toml"
        queue.write_text("this is not valid toml {{{", encoding="utf-8")

        result = read_queue()
        assert result == set()

    def test_no_ids_key(self, tmp_path):
        """TOML without an 'ids' key returns empty set (get default)."""
        queue = tmp_path / "regeneration_queue.toml"
        queue.write_text("other_key = 1", encoding="utf-8")

        result = read_queue()
        assert result == set()


# ── clear_queue ───────────────────────────────────────────────────

class TestClearQueue:
    """Tests for clear_queue() — resetting the queue to empty."""

    def test_creates_file_with_empty_ids(self, tmp_path):
        """When no queue exists, creates file containing ids = []."""
        queue = tmp_path / "regeneration_queue.toml"

        clear_queue()

        assert queue.exists()
        with open(queue, "rb") as f:
            data = tomllib.load(f)
        assert data == {"ids": []}

    def test_overwrites_existing_data(self, tmp_path):
        """Existing data is replaced with empty ids list."""
        queue = tmp_path / "regeneration_queue.toml"
        queue.write_text("ids = [1, 2, 3]", encoding="utf-8")

        clear_queue()

        with open(queue, "rb") as f:
            data = tomllib.load(f)
        assert data == {"ids": []}


# ── delete_queue ──────────────────────────────────────────────────

class TestDeleteQueue:
    """Tests for delete_queue() — removing the queue file entirely."""

    def test_deletes_existing_file(self, tmp_path):
        """File exists — deleted."""
        queue = tmp_path / "regeneration_queue.toml"
        queue.write_text("ids = [1, 2]", encoding="utf-8")

        delete_queue()

        assert not queue.exists()

    def test_no_error_when_file_missing(self):
        """File does not exist — no error raised."""
        delete_queue()


# ── _get_current_version ───────────────────────────────────────

class TestGetCurrentVersionId:
    """Tests for _get_current_version() — reading latest version id."""

    def _make_conn(self, fetchone_result):
        """Build a mock PG connection whose cursor returns *fetchone_result*."""
        cur = MagicMock()
        cur.fetchone.return_value = fetchone_result
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        return conn, cur

    def test_returns_version_id_when_row_exists(self):
        """Version table has a row — returns (id, version_name)."""
        conn, cur = self._make_conn((5, "36.2.2.249896"))
        tracker = MagicMock()

        result = _get_current_version(conn, tracker)

        assert result == (5, "36.2.2.249896")
        cur.execute.assert_called_once_with(
            "SELECT id, version_name FROM version ORDER BY id DESC LIMIT 1",
        )

    def test_calls_fatal_when_table_empty(self):
        """Version table has no rows — tracker.fatal is called."""
        conn, _ = self._make_conn(None)
        tracker = MagicMock()
        # The real ErrorTracker.fatal() calls sys.exit(); the code after
        # fatal() is unreachable.  Simulate that by raising on fatal.
        tracker.fatal.side_effect = SystemExit(1)

        with pytest.raises(SystemExit):
            _get_current_version(conn, tracker)

        tracker.fatal.assert_called_once()
        call_args = tracker.fatal.call_args[0]
        assert "No version row" in call_args[0]
