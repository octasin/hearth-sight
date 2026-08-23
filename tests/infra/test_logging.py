"""logging——ErrorTracker 退出码语义与 setup_logger 落点/轮转。

意图源: docs/specs/infra/logging/spec.md（级别表：fatal≠0 立即退出/error 累积
跑完退出 2/warn 不影响退出码；日志落 logs/pipeline/<时间戳>/，轮转保留 5 个）。
legacy 只测 ErrorTracker 四分支；setup_logger 三源落点、rotate_pipeline_logs、
_is_timestamp_dir 零覆盖——本版补齐。
"""

import logging
from unittest.mock import patch

import pytest

import src.infra.logging as logging_mod
from src.infra.logging import (
    ErrorTracker,
    rotate_pipeline_logs,
    set_pipeline_run_dir,
    setup_logger,
    _is_timestamp_dir,
)


@pytest.fixture
def tracker():
    logger = logging.getLogger("test.error_tracker")
    logger.addHandler(logging.NullHandler())
    return ErrorTracker(logger)


class TestErrorTracker:
    def test_error_accumulates_and_exit_codes(self, tracker):
        """spec：error 累积不中止，最终退出码 2；无 error 退出 0。"""
        assert tracker.error_count == 0
        with pytest.raises(SystemExit) as exc:
            tracker.summary_and_exit()
        assert exc.value.code == 0

        tracker.error("e1")
        tracker.error("e2")
        assert tracker.error_count == 2
        with pytest.raises(SystemExit) as exc:
            tracker.summary_and_exit()
        assert exc.value.code == 2

    def test_info_warn_do_not_count(self, tracker):
        """spec：warn/info 退出码 0——不进 error_count。"""
        tracker.info("milestone")
        tracker.warn("data oddity")
        assert tracker.error_count == 0

    def test_fatal_default_and_custom_exit_code(self, tracker):
        with pytest.raises(SystemExit) as exc:
            tracker.fatal("fatal error", "title")
        assert exc.value.code == 1
        with pytest.raises(SystemExit) as exc:
            tracker.fatal("fatal error", "title", exit_code=5)
        assert exc.value.code == 5


class TestTimestampDir:
    def test_valid_and_invalid_patterns(self):
        assert _is_timestamp_dir("2026-08-23_14-05") is True
        assert _is_timestamp_dir("2026-8-23_14-05") is True    # strptime 对非零填充宽容
        assert _is_timestamp_dir("2026-08-23") is False        # 缺时间
        assert _is_timestamp_dir("not_a_dir") is False
        assert _is_timestamp_dir("2026-13-40_99-99") is False  # 越界值


class TestRotatePipelineLogs:
    def test_keeps_newest_five_removes_rest(self, tmp_path):
        for i in range(8):  # 08-19 .. 08-26 共 8 个时间戳运行目录
            d = tmp_path / f"2026-08-{19 + i}_10-00"
            d.mkdir()
            (d / "step.log").write_text("x")
        not_a_run = tmp_path / "screenshots"
        not_a_run.mkdir()

        with patch.object(logging_mod, "_pipeline_log_base", return_value=tmp_path):
            rotate_pipeline_logs(max_keep=5)

        remaining = sorted(d.name for d in tmp_path.iterdir() if d.is_dir())
        # 保最新 5 个（22–26），19–21 删除；非时间戳目录不动
        assert remaining == [
            "2026-08-22_10-00", "2026-08-23_10-00", "2026-08-24_10-00",
            "2026-08-25_10-00", "2026-08-26_10-00", "screenshots",
        ]

    def test_missing_base_noop(self, tmp_path):
        with patch.object(logging_mod, "_pipeline_log_base", return_value=tmp_path / "nope"):
            rotate_pipeline_logs()  # 不应抛异常


class TestSetupLogger:
    """三源落点：run dir 优先 > log_dir 参数 > 默认 base（不触真实 logs/）。"""

    @pytest.fixture(autouse=True)
    def _clean_logger(self):
        logging_mod._active_pipeline_run_dir = None  # setter 不接受 None（Path(None) 炸），直接赋值复位
        yield
        logging_mod._active_pipeline_run_dir = None
        logging.getLogger("infra_test_step").handlers.clear()

    def test_lands_in_active_run_dir(self, tmp_path):
        run_dir = tmp_path / "run"
        set_pipeline_run_dir(run_dir)
        logger = setup_logger("infra_test_step", log_dir=tmp_path / "ignored")
        assert (run_dir / "infra_test_step.log").exists()

    def test_lands_in_log_dir_when_no_run_dir(self, tmp_path):
        logger = setup_logger("infra_test_step", log_dir=tmp_path)
        assert (tmp_path / "infra_test_step.log").exists()
        assert logging_mod._active_pipeline_run_dir is None

    def test_lands_in_default_base_when_no_explicit_dir(self, tmp_path):
        """第三源：run_dir 与 log_dir 均缺省 → 默认 logs/pipeline base。"""
        with patch.object(logging_mod, "_pipeline_log_base", return_value=tmp_path):
            logger = setup_logger("infra_test_step")
        assert (tmp_path / "infra_test_step.log").exists()

    def test_writes_start_banner_and_clears_handlers_on_reentry(self, tmp_path):
        logger = setup_logger("infra_test_step", log_dir=tmp_path)
        n_handlers = len(logger.handlers)
        logger2 = setup_logger("infra_test_step", log_dir=tmp_path)
        assert logger2 is logger
        assert len(logger.handlers) == n_handlers  # 重入不叠加 handler
        content = (tmp_path / "infra_test_step.log").read_text(encoding="utf-8")
        assert "[START] infra_test_step" in content
