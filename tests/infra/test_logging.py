"""Tests for ErrorTracker."""

import logging

import pytest

from src.infra.logging import ErrorTracker


@pytest.fixture
def tracker():
    logger = logging.getLogger("test")
    logger.addHandler(logging.NullHandler())
    return ErrorTracker(logger)


class TestError:
    def test_increments_error_count(self, tracker):
        assert tracker.error_count == 0
        tracker.error("something failed")
        assert tracker.error_count == 1

    def test_accumulates_across_calls(self, tracker):
        tracker.error("e1")
        tracker.error("e2")
        tracker.error("e3")
        assert tracker.error_count == 3


class TestFatal:
    def test_exits_with_default_code(self, tracker):
        with pytest.raises(SystemExit) as exc:
            tracker.fatal("fatal error", "title")
        assert exc.value.code == 1

    def test_exits_with_custom_code(self, tracker):
        with pytest.raises(SystemExit) as exc:
            tracker.fatal("fatal error", "title", exit_code=5)
        assert exc.value.code == 5


class TestSummaryAndExit:
    def test_exit_zero_when_no_errors(self, tracker):
        with pytest.raises(SystemExit) as exc:
            tracker.summary_and_exit()
        assert exc.value.code == 0

    def test_exit_two_when_errors_exist(self, tracker):
        tracker.error("e1")
        with pytest.raises(SystemExit) as exc:
            tracker.summary_and_exit()
        assert exc.value.code == 2
