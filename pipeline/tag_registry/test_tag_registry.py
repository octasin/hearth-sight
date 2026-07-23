"""Tests for tag_registry pipeline — finalize, tag inclusion, validation, retirement."""

import pytest

from src.pipeline.tag_registry.main import (
    step5b_tag_inclusion,
    step5c_validation_targets,
    step5e_retirement,
    step6_finalize,
)


# ── step6_finalize ──────────────────────────────────────────────────

class TestFinalize:
    def test_new_when_unknown_and_first_seen_this_version(self):
        tags = {
            "999": {"type": "unknown", "first_seen_version": "1.0"},
        }
        step6_finalize(tags, "1.0", set())
        assert tags["999"]["status"] == "new"

    def test_pending_when_unknown_older_version(self):
        tags = {
            "48": {"type": "unknown", "first_seen_version": "0.9"},
        }
        step6_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "pending"

    def test_done_when_type_is_annotated(self):
        tags = {
            "48": {"type": "scalar", "first_seen_version": "1.0"},
        }
        step6_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "done"

    def test_skips_status_changed_tags(self):
        tags = {
            "48": {"type": "unknown", "first_seen_version": "1.0"},
        }
        step6_finalize(tags, "1.0", {"48"})
        assert "status" not in tags["48"]

    def test_skips_retired_tags(self):
        tags = {
            "48": {"type": "unknown", "status": "retired", "first_seen_version": "0.9"},
        }
        step6_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "retired"

    def test_mixed_tags(self):
        tags = {
            "1": {"type": "unknown", "first_seen_version": "1.0"},
            "2": {"type": "scalar", "first_seen_version": "0.9"},
            "3": {"type": "unknown", "first_seen_version": "0.9", "status": "retired"},
        }
        step6_finalize(tags, "1.0", set())
        assert tags["1"]["status"] == "new"
        assert tags["2"]["status"] == "done"
        assert tags["3"]["status"] == "retired"

    def test_ignored_status_unchanged(self):
        tags = {
            "48": {"type": "ignored", "status": "review",
                    "first_seen_version": "0.9"},
        }
        step6_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "review"  # unchanged

    def test_ignored_preserves_new(self):
        tags = {
            "48": {"type": "ignored", "status": "new",
                    "first_seen_version": "1.0"},
        }
        step6_finalize(tags, "1.0", set())
        assert tags["48"]["status"] == "new"  # not pushed to done


# ── step5b_tag_inclusion ────────────────────────────────────────────

class TestTagInclusion:
    def test_reactivates_retired_tag(self):
        tags = {"48": {"status": "retired"}}
        card_counts = {"48": 100}
        seen, changed = step5b_tag_inclusion(tags, card_counts)
        assert tags["48"]["status"] == "review"
        assert tags["48"]["review_reason"] == "已退役 tag 重新出现"
        assert "48" in changed

    def test_active_tag_unaffected(self):
        tags = {"48": {"status": "done"}}
        seen, changed = step5b_tag_inclusion(tags, {"48": 100})
        assert tags["48"]["status"] == "done"
        assert "48" not in changed

    def test_new_tag_unaffected(self):
        tags = {"48": {"status": "new"}}
        seen, changed = step5b_tag_inclusion(tags, {"48": 100})
        assert tags["48"]["status"] == "new"

    def test_retired_tag_not_in_card_counts_stays_retired(self):
        tags = {"48": {"status": "done"}, "99": {"status": "retired"}}
        seen, changed = step5b_tag_inclusion(tags, {"48": 100})
        assert tags["99"]["status"] == "retired"


# ── step5c_validation_targets ───────────────────────────────────────

class TestValidationTargets:
    def test_new_unknown_skipped(self):
        tags = {"1": {"status": "new", "type": "unknown"}}
        targets, changed = step5c_validation_targets(tags)
        assert targets == set()

    def test_new_annotated_needs_validation(self):
        tags = {"1": {"status": "new", "type": "scalar"}}
        targets, changed = step5c_validation_targets(tags)
        assert "1" in targets

    def test_pending_unknown_skipped(self):
        tags = {"1": {"status": "pending", "type": "unknown"}}
        targets, changed = step5c_validation_targets(tags)
        assert targets == set()

    def test_pending_annotated_needs_validation(self):
        tags = {"1": {"status": "pending", "type": "scalar"}}
        targets, changed = step5c_validation_targets(tags)
        assert "1" in targets

    def test_done_unknown_demoted_to_pending(self):
        tags = {"1": {"status": "done", "type": "unknown"}}
        targets, changed = step5c_validation_targets(tags)
        assert tags["1"]["status"] == "pending"
        assert "1" in changed

    def test_done_annotated_needs_validation(self):
        tags = {"1": {"status": "done", "type": "scalar"}}
        targets, changed = step5c_validation_targets(tags)
        assert "1" in targets

    def test_review_unknown_demoted_to_pending(self):
        tags = {"1": {"status": "review", "type": "unknown"}}
        targets, changed = step5c_validation_targets(tags)
        assert tags["1"]["status"] == "pending"
        assert "review_reason" not in tags["1"]

    def test_retired_skipped(self):
        tags = {"1": {"status": "retired", "type": "unknown"}}
        targets, changed = step5c_validation_targets(tags)
        assert targets == set()

    def test_ignored_skipped_new(self):
        tags = {"1": {"status": "new", "type": "ignored"}}
        targets, changed = step5c_validation_targets(tags)
        assert targets == set()

    def test_ignored_skipped_done(self):
        tags = {"1": {"status": "done", "type": "ignored"}}
        targets, changed = step5c_validation_targets(tags)
        assert targets == set()
        assert tags["1"]["status"] == "done"  # unchanged

    def test_ignored_skipped_review(self):
        tags = {"1": {"status": "review", "type": "ignored",
                       "review_reason": "旧问题"}}
        targets, changed = step5c_validation_targets(tags)
        assert targets == set()
        assert tags["1"]["status"] == "review"  # unchanged, not demoted
        assert "review_reason" in tags["1"]


# ── step5e_retirement ───────────────────────────────────────────────

class TestRetirement:
    def test_retires_unseen_tag(self):
        tags = {"48": {"status": "done", "card_count": 100}}
        changed = step5e_retirement(tags, set(), set())
        assert tags["48"]["status"] == "retired"
        assert tags["48"]["card_count"] == 0
        assert "48" in changed

    def test_seen_in_game_tag_kept(self):
        tags = {"48": {"status": "done", "card_count": 100}}
        changed = step5e_retirement(tags, {"48"}, set())
        assert tags["48"]["status"] == "done"

    def test_seen_in_card_tag_kept(self):
        tags = {"48": {"status": "done"}}
        changed = step5e_retirement(tags, set(), {"48"})
        assert tags["48"]["status"] == "done"

    def test_mixed_seen_and_unseen(self):
        tags = {
            "1": {"status": "done"},
            "2": {"status": "done"},
            "3": {"status": "done"},
        }
        changed = step5e_retirement(tags, {"1"}, {"3"})
        assert tags["1"]["status"] == "done"
        assert tags["3"]["status"] == "done"
        assert tags["2"]["status"] == "retired"

    def test_partial_sources(self):
        tags = {"1": {"status": "done"}, "2": {"status": "done"}}
        changed = step5e_retirement(tags, {"1"}, set())
        assert tags["1"]["status"] == "done"
        assert tags["2"]["status"] == "retired"
