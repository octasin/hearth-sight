"""pipeline 测试共用 fixture（重写战役 2026-08-23 起）。"""

import logging

import pytest

from src.infra.logging import ErrorTracker


@pytest.fixture
def tracker():
    """真实 ErrorTracker：fatal 走真 sys.exit，测试用 pytest.raises(SystemExit) 断言。"""
    logger = logging.getLogger("pipeline-test")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    logger.propagate = False
    return ErrorTracker(logger)
