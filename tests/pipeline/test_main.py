"""意图源: docs/specs/pipeline/main.md（STEPS 唯一清单/拓扑排序/退出码三态/故障隔离）。"""

from unittest.mock import MagicMock, patch

import pytest

from src.pipeline.main import STEPS, _run_step, _topological_order, run


def _step_map():
    return {name: (display, deps, path) for name, display, deps, path in STEPS}


# --- STEPS 注册表（spec：唯一清单；顺序锁语义见模块头注释） ---


def test_registry_dependency_contract():
    deps = {name: d for name, _, d, _ in STEPS}
    # card_snapshot：数据依赖三表 + version，排在 card_text 后（快照完整性）
    assert set(deps["card_snapshot"]) == {"version", "card_asset_data", "card_tag", "card_text"}
    # card_text：数据依赖 + counterpart/related 顺序锁（PG 写屏障）
    assert {"card_counterpart", "card_related"} <= set(deps["card_text"])
    # card_image：末端锚点——依赖 card_snapshot 与 backup，且无人依赖它
    assert "card_snapshot" in deps["card_image"] and "backup" in deps["card_image"]
    assert all("card_image" not in d for d in deps.values())


def test_registry_module_paths_wellformed_and_unique():
    names = [name for name, _, _, _ in STEPS]
    assert len(names) == len(set(names))
    for name, _, _, path in STEPS:
        assert path.startswith("src.pipeline.") and name in path, f"{name}: bad path {path}"
    # 承重 step 存在性 pin：从注册表消失即红
    assert {"version", "card_asset_data", "card_tag", "card_text",
            "card_snapshot", "card_image", "tag_stats"} <= set(names)


# --- _topological_order（spec 执行流程 §1：环 → RuntimeError） ---


def test_real_graph_dependencies_come_before_dependents():
    order = _topological_order(_step_map())
    assert set(order) == {name for name, _, _, _ in STEPS}
    idx = {name: i for i, name in enumerate(order)}
    for name, _, deps, _ in STEPS:
        for dep in deps:
            assert idx[dep] < idx[name], f"{dep} must come before {name}"


def test_topo_cycle_raises_runtime_error():
    step_map = {
        "A": ("Alpha", ["B"], "src.pipeline.A"),
        "B": ("Beta", ["A"], "src.pipeline.B"),
    }
    with pytest.raises(RuntimeError, match="Circular dependency"):
        _topological_order(step_map)


def test_topo_empty_map_returns_empty():
    assert _topological_order({}) == []


def test_topo_single_node():
    assert _topological_order({"only": ("O", [], "src.pipeline.only")}) == ["only"]


def test_topo_linear_chain():
    order = _topological_order({
        "A": ("a", [], "p.A"), "B": ("b", ["A"], "p.B"), "C": ("c", ["B"], "p.C"),
    })
    idx = {n: i for i, n in enumerate(order)}
    assert idx["A"] < idx["B"] < idx["C"]


def test_topo_diamond():
    order = _topological_order({
        "A": ("a", [], "p.A"), "B": ("b", ["A"], "p.B"),
        "C": ("c", ["A"], "p.C"), "D": ("d", ["B", "C"], "p.D"),
    })
    idx = {n: i for i, n in enumerate(order)}
    assert idx["A"] < idx["B"] < idx["D"] and idx["A"] < idx["C"] < idx["D"]


def test_topo_multiple_roots():
    order = _topological_order({
        "X": ("x", [], "p.X"), "Y": ("y", [], "p.Y"), "Z": ("z", ["X", "Y"], "p.Z"),
    })
    assert order.index("Z") == 2


# --- _run_step（spec 执行流程 §3：退出码三态 + exception） ---


def _stub_module(exit_code=None, exc=None):
    mod = MagicMock()
    if exc is not None:
        mod.run.side_effect = exc
    else:
        mod.run.side_effect = SystemExit(exit_code)
    return mod


def _run_with(mod, tracker):
    with patch("importlib.import_module", return_value=mod):
        return _run_step("x", "src.pipeline.x", tracker)


def test_run_step_exit_zero_completed(tracker):
    assert _run_with(_stub_module(0), tracker) == "completed"


def test_run_step_exit_two_completed_with_errors(tracker):
    assert _run_with(_stub_module(2), tracker) == "completed_with_errors"


def test_run_step_exit_one_fatal(tracker):
    assert _run_with(_stub_module(1), tracker) == "fatal"


def test_run_step_non_int_exit_code_treated_as_fatal(tracker):
    assert _run_with(_stub_module("boom"), tracker) == "fatal"  # sys.exit("msg") → 视同 fatal


def test_run_step_uncaught_exception_recorded(tracker):
    assert _run_with(_stub_module(exc=RuntimeError("crash")), tracker) == "exception"


# --- run()（spec 执行流程 §2/§4：fatal 熔断后续 + 汇总报告） ---


def _patched_pipeline(steps, statuses):
    tiny = [(n, n.upper(), d, f"src.pipeline.{n}") for n, d in steps]
    return (
        patch("src.pipeline.main.STEPS", tiny),
        patch("src.pipeline.main.set_pipeline_run_dir"),
        patch("src.pipeline.main.setup_logger", return_value=MagicMock()),
        patch("src.pipeline.main.rotate_pipeline_logs"),
        patch("src.pipeline.main._report"),
        patch("src.pipeline.main._run_step", side_effect=statuses),
    )


def test_run_fatal_halts_subsequent_steps():
    p_steps, p_dir, p_log, p_rot, p_report, p_run = _patched_pipeline(
        [("a", []), ("b", ["a"])], ["fatal"])
    with p_steps, p_dir, p_log, p_rot, p_report as mock_report, p_run as mock_run:
        with pytest.raises(SystemExit) as exc:
            run()
    assert mock_run.call_count == 1  # b 未执行——故障隔离
    assert mock_report.call_args[0][0] == [("a", "fatal")]
    assert exc.value.code == 2  # error 计入 → 退出码 2


def test_run_completes_all_steps_in_order():
    p_steps, p_dir, p_log, p_rot, p_report, p_run = _patched_pipeline(
        [("a", []), ("b", ["a"])], ["completed", "completed"])
    with p_steps, p_dir, p_log, p_rot, p_report as mock_report, p_run as mock_run:
        with pytest.raises(SystemExit) as exc:
            run()
    assert [c.args[0] for c in mock_run.call_args_list] == ["a", "b"]
    assert exc.value.code == 0
