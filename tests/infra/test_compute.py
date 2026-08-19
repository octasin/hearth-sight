"""Tests for CompositeEngine and compute functions.

Strategy: all compute functions accept a ``conn`` object with ``.cursor()``.
We inject MagicMock-based conn/cursor that return pre-set data rather than
hitting a real PG.  This makes the tests fast and deterministic.
"""

from unittest.mock import MagicMock, patch

import pytest

from src.infra.compute import (
    CompositeEngine,
    _compute_boolean_sources,
    _compute_direct,
    _compute_fills,
    _compute_label_fills,
    get_engine,
)


# ── Helpers ───────────────────────────────────────────────────────

def _make_cursor(fetchone_values):
    """Build a mock cursor that returns *fetchone_values* in sequence from
    successive ``.fetchone()`` calls.  Pass ``None`` for a no-row result."""
    cur = MagicMock()
    cur.fetchone.side_effect = list(fetchone_values)
    return cur


def _make_conn(cur):
    """Wrap *cur* in a mock connection whose ``.cursor()`` returns *cur*."""
    conn = MagicMock()
    conn.cursor.return_value = cur
    return conn


# ── _compute_fills ────────────────────────────────────────────────

class TestComputeFills:
    """Tests for _compute_fills — enum_set / id_set computation."""

    def test_single_source_match(self):
        """Single source with matching tag returns [value]."""
        cur = _make_cursor([(2703,)])
        conn = _make_conn(cur)
        sources = [{"id": 2703}]

        result = _compute_fills(conn, 48198, sources)
        assert result == [2703]
        cur.execute.assert_called_once_with(
            "SELECT value FROM card_tag WHERE dbf_id = %s AND tag_id = %s AND value > 0",
            (48198, 2703),
        )

    def test_multiple_sources_all_match(self):
        """All sources match — all values returned in order."""
        cur = _make_cursor([(100,), (200,)])
        conn = _make_conn(cur)
        sources = [{"id": 1}, {"id": 2}]

        result = _compute_fills(conn, 48198, sources)
        assert result == [100, 200]
        assert cur.execute.call_count == 2

    def test_mixed_match(self):
        """Some sources match, some do not — only matching values returned."""
        cur = _make_cursor([(100,), None])
        conn = _make_conn(cur)
        sources = [{"id": 1}, {"id": 2}]

        result = _compute_fills(conn, 48198, sources)
        assert result == [100]

    def test_no_matches_returns_none(self):
        """No source returns a row — None."""
        cur = _make_cursor([None, None])
        conn = _make_conn(cur)
        sources = [{"id": 1}, {"id": 2}]

        result = _compute_fills(conn, 48198, sources)
        assert result is None

    def test_empty_sources_returns_none(self):
        """Empty sources — no queries, None."""
        cur = _make_cursor([])
        conn = _make_conn(cur)

        result = _compute_fills(conn, 48198, [])
        assert result is None
        cur.execute.assert_not_called()

    def test_skips_entry_without_id(self):
        """Entry missing 'id' key is skipped."""
        cur = _make_cursor([(100,)])
        conn = _make_conn(cur)
        sources = [{"source": "tag"}, {"id": 2}]

        result = _compute_fills(conn, 48198, sources)
        assert result == [100]
        assert cur.execute.call_count == 1

    def test_skips_non_dict_entry(self):
        """Non-dict entry is skipped."""
        cur = _make_cursor([(100,)])
        conn = _make_conn(cur)
        sources = ["not_a_dict", {"id": 2}]

        result = _compute_fills(conn, 48198, sources)
        assert result == [100]

    def test_closes_cursor(self):
        """Cursor is closed after use."""
        cur = _make_cursor([(100,)])
        conn = _make_conn(cur)

        _compute_fills(conn, 48198, [{"id": 1}])
        cur.close.assert_called_once()


# ── _compute_boolean_sources ──────────────────────────────────────

class TestComputeBooleanSources:
    """Tests for _compute_boolean_sources — OR-of-AND-groups computation."""

    def test_single_group_all_match(self):
        """Every entry in a group matches — True."""
        cur = _make_cursor([(1,), (1,)])
        conn = _make_conn(cur)
        sources = [[{"id": 100}, {"id": 200}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is True
        assert cur.execute.call_count == 2

    def test_single_group_one_fails(self):
        """One entry has no row — group fails — False."""
        cur = _make_cursor([(1,), None])
        conn = _make_conn(cur)
        sources = [[{"id": 100}, {"id": 200}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is False

    def test_first_group_matches_short_circuits(self):
        """First OR group matches — remaining groups not evaluated."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = [[{"id": 100}], [{"id": 200}], [{"id": 300}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is True
        assert cur.execute.call_count == 1

    def test_second_group_matches(self):
        """First group fails, second matches — True."""
        cur = _make_cursor([None, (1,)])
        conn = _make_conn(cur)
        sources = [[{"id": 100}], [{"id": 200}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is True

    def test_no_group_matches(self):
        """No group fully matches — False."""
        cur = _make_cursor([None, None])
        conn = _make_conn(cur)
        sources = [[{"id": 100}], [{"id": 200}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is False

    def test_empty_sources_returns_none(self):
        """Empty sources list — None."""
        cur = _make_cursor([])
        conn = _make_conn(cur)

        result = _compute_boolean_sources(conn, 48198, [])
        assert result is None

    def test_skips_non_list_group(self):
        """Non-list entry in sources — skipped (continue)."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = ["not_a_list", [{"id": 100}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is True

    def test_skips_non_dict_in_group(self):
        """Non-dict within a group — skipped in AND evaluation."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = [["not_a_dict", {"id": 100}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is True

    def test_skips_entry_without_id_in_group(self):
        """Entry without 'id' — skipped, does not break the AND group."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = [[{}, {"id": 100}]]

        result = _compute_boolean_sources(conn, 48198, sources)
        assert result is True
        assert cur.execute.call_count == 1

    def test_sql_uses_value_gte_1(self):
        """Boolean sources use value >= 1 (not value > 0 like fills)."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = [[{"id": 100}]]

        _compute_boolean_sources(conn, 48198, sources)
        cur.execute.assert_called_once_with(
            "SELECT value FROM card_tag WHERE dbf_id = %s AND tag_id = %s AND value >= 1",
            (48198, 100),
        )

    def test_closes_cursor_on_match(self):
        """Cursor closed before returning True."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)

        _compute_boolean_sources(conn, 48198, [[{"id": 100}]])
        cur.close.assert_called_once()

    def test_closes_cursor_on_no_match(self):
        """Cursor closed before returning False."""
        cur = _make_cursor([None])
        conn = _make_conn(cur)

        _compute_boolean_sources(conn, 48198, [[{"id": 100}]])
        cur.close.assert_called_once()


# ── _compute_label_fills ──────────────────────────────────────────

class TestComputeLabelFills:
    """Tests for _compute_label_fills — label_set computation."""

    def test_single_source_match_with_name(self):
        """Match — returns entry's 'name'."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = [{"id": 2703, "name": "龙"}]

        result = _compute_label_fills(conn, 48198, sources)
        assert result == ["龙"]

    def test_match_without_name_uses_tag_id_fallback(self):
        """No 'name' key — label is 'tag_{id}'."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = [{"id": 2703}]

        result = _compute_label_fills(conn, 48198, sources)
        assert result == ["tag_2703"]

    def test_multiple_sources_mixed(self):
        """Some match, some don't — names of matching entries only."""
        cur = _make_cursor([(1,), None, (1,)])
        conn = _make_conn(cur)
        sources = [
            {"id": 1, "name": "A"},
            {"id": 2, "name": "B"},
            {"id": 3, "name": "C"},
        ]

        result = _compute_label_fills(conn, 48198, sources)
        assert result == ["A", "C"]

    def test_no_matches_returns_none(self):
        """No source has a matching row — None."""
        cur = _make_cursor([None])
        conn = _make_conn(cur)
        sources = [{"id": 1, "name": "A"}]

        result = _compute_label_fills(conn, 48198, sources)
        assert result is None

    def test_empty_sources_returns_none(self):
        """Empty sources — None."""
        conn = _make_conn(MagicMock())

        result = _compute_label_fills(conn, 48198, [])
        assert result is None

    def test_skips_entry_without_id(self):
        """Entry missing 'id' — skipped."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = [{"name": "A"}, {"id": 1, "name": "B"}]

        result = _compute_label_fills(conn, 48198, sources)
        assert result == ["B"]
        assert cur.execute.call_count == 1

    def test_skips_non_dict_entry(self):
        """Non-dict entry — skipped."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)
        sources = ["bad", {"id": 1, "name": "A"}]

        result = _compute_label_fills(conn, 48198, sources)
        assert result == ["A"]

    def test_closes_cursor(self):
        """Cursor is closed."""
        cur = _make_cursor([(1,)])
        conn = _make_conn(cur)

        _compute_label_fills(conn, 48198, [{"id": 1, "name": "A"}])
        cur.close.assert_called_once()


# ── _compute_direct ───────────────────────────────────────────────

class TestComputeDirect:
    """Tests for _compute_direct — number computation with optional default."""

    def test_match_returns_value(self):
        """Tag found — returns its value."""
        cur = _make_cursor([(42,)])
        conn = _make_conn(cur)
        source = {"id": 100}

        result = _compute_direct(conn, 48198, source)
        assert result == 42

    def test_no_match_uses_default(self):
        """No tag row — returns configured default."""
        cur = _make_cursor([None])
        conn = _make_conn(cur)
        source = {"id": 100, "default": 10}

        result = _compute_direct(conn, 48198, source)
        assert result == 10

    def test_no_match_no_default(self):
        """No tag row and no default — None."""
        cur = _make_cursor([None])
        conn = _make_conn(cur)
        source = {"id": 100}

        result = _compute_direct(conn, 48198, source)
        assert result is None

    def test_no_id_returns_none(self):
        """Source dict without 'id' — None, no query executed."""
        cur = _make_cursor([])
        conn = _make_conn(cur)

        result = _compute_direct(conn, 48198, {"not_id": 100})
        assert result is None
        cur.execute.assert_not_called()

    def test_default_zero_returned(self):
        """Default of 0 is returned (not treated as falsy)."""
        cur = _make_cursor([None])
        conn = _make_conn(cur)
        source = {"id": 100, "default": 0}

        result = _compute_direct(conn, 48198, source)
        assert result == 0

    def test_sql_no_value_filter(self):
        """SQL has no value > 0 clause (unlike fills/boolean)."""
        cur = _make_cursor([(42,)])
        conn = _make_conn(cur)
        source = {"id": 100}

        _compute_direct(conn, 48198, source)
        cur.execute.assert_called_once_with(
            "SELECT value FROM card_tag WHERE dbf_id = %s AND tag_id = %s",
            (48198, 100),
        )

    def test_closes_cursor(self):
        """Cursor is closed."""
        cur = _make_cursor([(42,)])
        conn = _make_conn(cur)

        _compute_direct(conn, 48198, {"id": 100})
        cur.close.assert_called_once()


# ── _compute_one dispatch ─────────────────────────────────────────

class TestComputeOneDispatch:
    """Tests that _compute_one dispatches to the correct function by field type."""

    @pytest.fixture
    def engine(self):
        return CompositeEngine()

    @pytest.fixture
    def conn(self):
        return MagicMock()

    def test_enum_set_dispatches_to_fills(self, engine, conn):
        """type=enum_set dispatches to _compute_fills with sources."""
        sources = [{"id": 1}]
        with patch("src.infra.compute._compute_fills", return_value=[5]) as mock:
            result = engine._compute_one(conn, 100,
                                         {"type": "enum_set", "sources": sources})
        mock.assert_called_once_with(conn, 100, sources)
        assert result == [5]

    def test_id_set_dispatches_to_fills(self, engine, conn):
        """type=id_set dispatches to _compute_fills with sources."""
        sources = [{"id": 42}]
        with patch("src.infra.compute._compute_fills", return_value=[10]) as mock:
            result = engine._compute_one(conn, 200,
                                         {"type": "id_set", "sources": sources})
        mock.assert_called_once_with(conn, 200, sources)
        assert result == [10]

    def test_label_set_dispatches_to_label_fills(self, engine, conn):
        """type=label_set dispatches to _compute_label_fills."""
        sources = [{"id": 1, "name": "A"}]
        with patch("src.infra.compute._compute_label_fills", return_value=["A"]) as mock:
            result = engine._compute_one(conn, 300,
                                         {"type": "label_set", "sources": sources})
        mock.assert_called_once_with(conn, 300, sources)
        assert result == ["A"]

    def test_boolean_dispatches_to_boolean_sources(self, engine, conn):
        """type=boolean dispatches to _compute_boolean_sources."""
        sources = [[{"id": 1}]]
        with patch("src.infra.compute._compute_boolean_sources",
                   return_value=True) as mock:
            result = engine._compute_one(conn, 400,
                                         {"type": "boolean", "sources": sources})
        mock.assert_called_once_with(conn, 400, sources)
        assert result is True

    def test_number_dispatches_to_direct(self, engine, conn):
        """type=number dispatches to _compute_direct with source (singular)."""
        source = {"id": 7}
        with patch("src.infra.compute._compute_direct", return_value=42) as mock:
            result = engine._compute_one(conn, 500,
                                         {"type": "number", "source": source})
        mock.assert_called_once_with(conn, 500, source)
        assert result == 42

    def test_unknown_type_returns_none(self, engine, conn):
        """Unknown type string — None."""
        result = engine._compute_one(conn, 100, {"type": "unknown_xyz"})
        assert result is None

    def test_no_type_key_returns_none(self, engine, conn):
        """Field dict without 'type' key — None (get defaults to '')."""
        result = engine._compute_one(conn, 100, {"sources": [{"id": 1}]})
        assert result is None

    def test_empty_string_type_returns_none(self, engine, conn):
        """type="" — None."""
        result = engine._compute_one(conn, 100, {"type": ""})
        assert result is None


# ── compute / compute_one public methods ──────────────────────────

class TestComputePublic:
    """Tests for the public compute() and compute_one() — mock PG connection."""

    @pytest.fixture
    def engine(self):
        return CompositeEngine()

    def test_compute_with_defs(self, engine):
        """compute() iterates _defs, returns {col: value} for non-None results."""
        engine._defs = {
            "bg_disabled_races": {"type": "enum_set", "sources": [{"id": 2703}]},
            "bg_has_effect": {"type": "boolean", "sources": [[{"id": 1591}]]},
            "bg_unknown": {"type": "unknown"},
        }
        mock_conn = MagicMock()

        with patch("src.infra.compute.connect", return_value=mock_conn):
            with patch.object(engine, "_compute_one",
                              side_effect=[[20, 21], True, None]) as mock_compute:
                result = engine.compute(48198)
                assert mock_compute.call_count == 3

        assert result == {"bg_disabled_races": [20, 21], "bg_has_effect": True}
        mock_conn.close.assert_called_once()

    def test_compute_empty_defs(self, engine):
        """Empty _defs — no connect, no queries, empty dict."""
        engine._defs = {}

        result = engine.compute(48198)
        assert result == {}

    def test_compute_one_found(self, engine):
        """compute_one() for existing column returns the computed value."""
        engine._defs = {"bg_count": {"type": "number", "source": {"id": 100}}}
        mock_conn = MagicMock()

        with patch("src.infra.compute.connect", return_value=mock_conn):
            with patch.object(engine, "_compute_one", return_value=42):
                result = engine.compute_one(48198, "bg_count")

        assert result == 42
        mock_conn.close.assert_called_once()

    def test_compute_one_not_found(self, engine):
        """compute_one() for unknown column returns None (early return, no PG)."""
        engine._defs = {"existing": {"type": "number", "source": {"id": 1}}}

        with patch("src.infra.compute.connect") as mock_connect:
            result = engine.compute_one(48198, "nonexistent")

        assert result is None
        mock_connect.assert_not_called()

    def test_compute_closes_connection_on_error(self, engine):
        """Connection is closed in finally even if _compute_one raises."""
        engine._defs = {"col": {"type": "number", "source": {"id": 1}}}
        mock_conn = MagicMock()

        with patch("src.infra.compute.connect", return_value=mock_conn):
            with patch.object(engine, "_compute_one",
                              side_effect=RuntimeError("boom")):
                with pytest.raises(RuntimeError):
                    engine.compute(48198)

        mock_conn.close.assert_called_once()


# ── get_engine singleton ──────────────────────────────────────────

class TestGetEngine:
    """Tests for get_engine() singleton behaviour."""

    def test_returns_composite_engine_instance(self):
        """get_engine() returns a CompositeEngine."""
        e = get_engine()
        assert isinstance(e, CompositeEngine)

    def test_returns_same_instance_on_repeated_calls(self):
        """Multiple calls return the same singleton object."""
        e1 = get_engine()
        e2 = get_engine()
        assert e1 is e2
