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
        """Version table has a row — returns (id, version_name, core_hash)."""
        conn, cur = self._make_conn((5, "36.2.2.249896", "abc123"))
        tracker = MagicMock()

        result = _get_current_version(conn, tracker)

        assert result == (5, "36.2.2.249896", "abc123")
        cur.execute.assert_called_once_with(
            "SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1",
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


# ── regenerate() 全链路（外部依赖全 mock）──────────────────────────

class TestRegenerateRunSummary:
    """渲染 → 搬图 current/ → 产运行摘要（runs/<version>_<run>.toml, scope="regen"）。

    同时钉住 NameError 修复：渲染完成后的日志/返回值消费 RenderResult。
    """

    def test_regenerate_writes_run_summary(self, tmp_path):
        import logging as _logging
        import tomllib
        from contextlib import ExitStack
        from unittest.mock import MagicMock, patch

        from src.card_image.render import RenderResult
        from src.infra.logging import ErrorTracker

        card_dir = tmp_path / "card_images"
        current = card_dir / "current"
        staging = card_dir / "staging"
        current.mkdir(parents=True)
        staging.mkdir(parents=True)
        game_root = tmp_path / "game"
        dll = game_root / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"
        dll.parent.mkdir(parents=True)
        dll.write_bytes(b"dll")

        conn = MagicMock()
        cur = MagicMock()
        cur.fetchone.return_value = (7, "1.2.3.4", "abc123def")
        conn.cursor.return_value.__enter__.return_value = cur

        card = MagicMock()
        card.dbf_id = 100
        entries = [{"outName": "100"}]

        def fake_render_loop(*a, **kw):
            (staging / "100.webp").write_bytes(b"x")
            (staging / "100_bgs.webp").write_bytes(b"x")
            return RenderResult(2, [], 0)

        tracker = ErrorTracker(_logging.getLogger("test"))
        with ExitStack() as st:
            st.enter_context(patch.object(_regen_mod, "_get_game_root", return_value=str(game_root)))
            st.enter_context(patch.object(_regen_mod, "_get_pg_connection", return_value=conn))
            st.enter_context(patch("src.pipeline.card_text.freshness.pending_changes",
                                   return_value=(False, [])))
            st.enter_context(patch("src.pipeline.card_text.freshness.card_text_row_count",
                                   return_value=5))
            st.enter_context(patch.object(_regen_mod, "load_cards", return_value=[card]))
            st.enter_context(patch.object(_regen_mod, "generate_entries",
                                          return_value=(entries, 0, 0)))
            st.enter_context(patch.object(_regen_mod, "split_batches", return_value=[entries]))
            st.enter_context(patch.object(_regen_mod, "check_injection", return_value=True))
            st.enter_context(patch.object(_regen_mod, "run_render_loop",
                                          side_effect=fake_render_loop))
            st.enter_context(
                patch("src.infra.core_hash.core_hash.compute", return_value="abc123def"))
            st.enter_context(patch.object(_regen_mod, "CARD_IMAGES_DIR", card_dir))
            st.enter_context(patch.object(_regen_mod, "CURRENT_DIR", current))
            st.enter_context(patch.object(_regen_mod, "STAGING_DIR", staging))
            collected = _regen_mod.regenerate([100, 999], tracker=tracker)

        assert collected == 2
        assert (current / "100.webp").exists()
        assert (current / "100_bgs.webp").exists()

        runs = list((card_dir / "runs").glob("1.2.3.4_*.toml"))
        assert len(runs) == 1
        with open(runs[0], "rb") as f:
            s = tomllib.load(f)
        assert s["scope"] == "regen"
        assert s["version_name"] == "1.2.3.4"
        assert s["core_hash"] == "abc123def"
        assert s["requested"] == 2
        assert s["skipped"] == 1
        assert s["entries"] == 1
        assert s["collected"] == 2
        assert s["moved"] == 2
        assert s["missing"] == []
        assert s["evidence_dir"] == f"logs/card_image/v1.2.3.4/{s['run_id']}"

    def test_core_hash_mismatch_fatals(self, tmp_path):
        """活体核心哈希与 PG 版本行不一致（游戏更新而 version 管线未跑）→ fatal。"""
        import logging as _logging
        from contextlib import ExitStack
        from unittest.mock import MagicMock, patch

        from src.infra.logging import ErrorTracker

        conn = MagicMock()
        cur = MagicMock()
        cur.fetchone.return_value = (7, "1.2.3.4", "abc123")
        conn.cursor.return_value.__enter__.return_value = cur

        tracker = ErrorTracker(_logging.getLogger("test"))
        tracker.fatal = lambda *a, **kw: (_ for _ in ()).throw(SystemExit(2))

        game_root = tmp_path / "game"
        dll = game_root / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"
        dll.parent.mkdir(parents=True)
        dll.write_bytes(b"dll")

        with ExitStack() as st:
            st.enter_context(patch.object(_regen_mod, "_get_game_root", return_value=str(game_root)))
            st.enter_context(patch.object(_regen_mod, "_get_pg_connection", return_value=conn))
            st.enter_context(patch("src.pipeline.card_text.freshness.pending_changes",
                                   return_value=(False, [])))
            st.enter_context(patch("src.pipeline.card_text.freshness.card_text_row_count",
                                   return_value=5))
            st.enter_context(patch.object(_regen_mod, "load_cards", return_value=[]))
            st.enter_context(
                patch("src.infra.core_hash.core_hash.compute", return_value="zzz999"))
            with pytest.raises(SystemExit):
                _regen_mod.regenerate([100], tracker=tracker)
