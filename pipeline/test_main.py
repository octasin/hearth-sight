"""Tests for pipeline/main.py — STEPS list, topological ordering."""

import pytest

from src.pipeline.main import STEPS, _topological_order


class TestStepsList:
    def test_card_raw_removed(self):
        """card_raw has been deleted — should not appear in STEPS."""
        names = {name for name, _, _, _ in STEPS}
        assert "card_raw" not in names

    def test_card_snapshot_present(self):
        names = {name for name, _, _, _ in STEPS}
        assert "card_snapshot" in names

    def test_tag_stats_present(self):
        names = {name for name, _, _, _ in STEPS}
        assert "tag_stats" in names

    def test_card_asset_data_depends_only_on_version(self):
        """card_asset_data no longer depends on card_raw."""
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        _, deps, _ = step_map["card_asset_data"]
        assert deps == ["version"]

    def test_card_snapshot_depends_on_version_and_three_tables(self):
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        _, deps, _ = step_map["card_snapshot"]
        assert "version" in deps
        assert "card_asset_data" in deps
        assert "card_tag" in deps
        assert "card_text" in deps

    def test_card_image_depends_on_card_snapshot(self):
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        _, deps, _ = step_map["card_image"]
        assert "card_snapshot" in deps

    def test_all_steps_have_valid_module_paths(self):
        for name, display, deps, path in STEPS:
            assert path.startswith("src.pipeline."), f"{name}: bad path"
            assert name in path, f"{name}: path mismatch"

    def test_no_duplicate_names(self):
        names = [name for name, _, _, _ in STEPS]
        assert len(names) == len(set(names))


class TestTopologicalOrder:
    def test_returns_valid_order(self):
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        order = _topological_order(step_map)
        assert len(order) == len(STEPS)

    def test_all_steps_included(self):
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        order = _topological_order(step_map)
        names = {name for name, _, _, _ in STEPS}
        assert set(order) == names

    def test_dependencies_before_dependents(self):
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        order = _topological_order(step_map)
        order_idx = {name: i for i, name in enumerate(order)}

        for name, display, deps, path in STEPS:
            for dep in deps:
                assert order_idx[dep] < order_idx[name], \
                    f"{dep} must come before {name}"

    def test_card_snapshot_after_card_text(self):
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        order = _topological_order(step_map)
        ct_idx = order.index("card_text")
        cs_idx = order.index("card_snapshot")
        assert ct_idx < cs_idx

    def test_card_image_last(self):
        step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
        order = _topological_order(step_map)
        assert order[-1] == "card_image"


class TestTopologicalOrderEdgeCases:
    def test_circular_dependency_raises_runtime_error(self):
        """A→B→A cycle raises RuntimeError with a descriptive message."""
        step_map = {
            "A": ("Alpha", ["B"], "src.pipeline.A"),
            "B": ("Beta", ["A"], "src.pipeline.B"),
        }
        with pytest.raises(RuntimeError, match="Circular dependency"):
            _topological_order(step_map)

    def test_empty_step_map_returns_empty_list(self):
        """No steps in map → empty order."""
        order = _topological_order({})
        assert order == []

    def test_single_node_no_dependencies(self):
        """One step with no dependencies → single-element list."""
        step_map = {
            "only_step": ("Only", [], "src.pipeline.only_step"),
        }
        order = _topological_order(step_map)
        assert order == ["only_step"]

    def test_custom_step_map_linear_chain(self):
        """Linear chain: C depends on B, B depends on A."""
        step_map = {
            "A": ("Alpha", [], "src.pipeline.A"),
            "B": ("Beta", ["A"], "src.pipeline.B"),
            "C": ("Gamma", ["B"], "src.pipeline.C"),
        }
        order = _topological_order(step_map)
        order_idx = {name: i for i, name in enumerate(order)}
        assert order_idx["A"] < order_idx["B"] < order_idx["C"]
        assert set(order) == {"A", "B", "C"}

    def test_custom_step_map_diamond(self):
        """Diamond dependency: D depends on B and C, both depend on A."""
        step_map = {
            "A": ("Alpha", [], "src.pipeline.A"),
            "B": ("Beta", ["A"], "src.pipeline.B"),
            "C": ("Gamma", ["A"], "src.pipeline.C"),
            "D": ("Delta", ["B", "C"], "src.pipeline.D"),
        }
        order = _topological_order(step_map)
        order_idx = {name: i for i, name in enumerate(order)}
        assert order_idx["A"] < order_idx["B"]
        assert order_idx["A"] < order_idx["C"]
        assert order_idx["B"] < order_idx["D"]
        assert order_idx["C"] < order_idx["D"]
        assert set(order) == {"A", "B", "C", "D"}

    def test_custom_step_map_multiple_roots(self):
        """Multiple independent root nodes."""
        step_map = {
            "X": ("XRay", [], "src.pipeline.X"),
            "Y": ("Yankee", [], "src.pipeline.Y"),
            "Z": ("Zulu", ["X", "Y"], "src.pipeline.Z"),
        }
        order = _topological_order(step_map)
        order_idx = {name: i for i, name in enumerate(order)}
        assert order_idx["X"] < order_idx["Z"]
        assert order_idx["Y"] < order_idx["Z"]
        assert set(order) == {"X", "Y", "Z"}
