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

    def test_tag_version_count_present(self):
        names = {name for name, _, _, _ in STEPS}
        assert "tag_version_count" in names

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
