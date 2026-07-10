"""BDD scenario tests for card_image pipeline — full/incremental export, checkpoint/resume.

Game interaction (_run_one_batch, injection) is mocked. File I/O and convergence
logic run against tmp_path.
"""

import json
import os
import tomllib
import tomli_w
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from src.pipeline.card_image.render import (
    split_batches,
    _load_checkpoint,
    _save_checkpoint,
    run_render_loop,
)
from src.pipeline.card_image.entries import generate_entries, Card


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_entry(dbf_id, outName=None, **kw):
    base = {
        "cardID": f"TEST_{dbf_id}",
        "premium": "NORMAL",
        "width": 512, "height": 707,
        "dynamic": False, "noChange": False, "export": True,
        "folder": "export",
        "waitTime": 0.1,
        "tags": {},
        "dbf_id": dbf_id,
        "useHeroStyle": False,
        "useBattlegroundsStyle": False,
        "outName": outName or str(dbf_id),
    }
    base.update(kw)
    return base


def _write_state(state_dir, **kw):
    state = {"version_name": "1.0", "core_hash": "test_hash",
             "exported_at": "2026-01-01T00:00:00+00:00", "webp_count": 0, **kw}
    state_dir.mkdir(parents=True, exist_ok=True)
    with open(state_dir / "state.toml", "wb") as f:
        tomli_w.dump(state, f)


def _write_checkpoint(ck_path, **kw):
    data = {"version_name": "1.0", "core_hash": "test_hash", "scope": "full",
            "completed": [], "missing": [], "crash_retry": [], **kw}
    ck_path.parent.mkdir(parents=True, exist_ok=True)
    with open(ck_path, "wb") as f:
        tomli_w.dump(data, f)


@pytest.fixture
def dirs(tmp_path):
    """Set up card_images directory structure with current/ and staging/."""
    base = tmp_path / "card_images"
    (base / "current").mkdir(parents=True)
    (base / "staging").mkdir(parents=True)
    (base / "previous").mkdir(parents=True)
    return base


@pytest.fixture
def entries():
    """3 small batches, 3 cards each."""
    batch1 = [_make_entry(100 + i) for i in range(3)]
    batch2 = [_make_entry(200 + i) for i in range(3)]
    batch3 = [_make_entry(300 + i) for i in range(3)]
    return [batch1, batch2, batch3]


@pytest.fixture
def game_root(tmp_path):
    gr = tmp_path / "game"
    gr.mkdir()
    return gr


def _mock_run_one_batch_success(entries, batch_index, total_batches,
                                 game_root, staging_dir, tracker):
    """Simulate successful batch: create all expected WebP files."""
    for e in entries:
        (staging_dir / f"{e['outName']}.webp").write_text("fake")
    return len(entries), [], []


def _mock_run_one_batch_missing(entries, batch_index, total_batches,
                                 game_root, staging_dir, tracker):
    """Return all cards as collected but some fail."""
    collected = 0
    for i, e in enumerate(entries):
        if i < len(entries) - 1:  # last one fails
            (staging_dir / f"{e['outName']}.webp").write_text("fake")
            collected += 1
    return collected, [], []


# ── Unit tests ───────────────────────────────────────────────────────────────

class TestSplitBatches:
    def test_small_input(self):
        entries = [_make_entry(1), _make_entry(2)]
        result = split_batches(entries)
        assert len(result) == 1
        assert len(result[0]) == 2

    def test_group_by_dbf_id_not_split(self):
        """Same dbf_id variants stay together."""
        entries = [_make_entry(1, "1"), _make_entry(1, "1_hero")]
        result = split_batches(entries)
        assert len(result) == 1

    def test_deterministic(self):
        """Same input always produces same batches."""
        entries = [_make_entry(i) for i in range(2500)]
        b1 = split_batches(entries)
        b2 = split_batches(entries)
        assert [[e["dbf_id"] for e in b] for b in b1] == \
               [[e["dbf_id"] for e in b] for b in b2]


class TestGenerateEntries:
    def test_type_blacklist(self):
        card = Card(dbf_id=1, guid="T1", set_id=1, tags={"202": 6}, card_type=6)
        entries, bl, _ = generate_entries([card])
        assert len(entries) == 0
        assert bl == 1

    def test_type_not_blacklisted(self):
        card = Card(dbf_id=1, guid="T1", set_id=1, tags={"202": 4}, card_type=4)
        entries, bl, _ = generate_entries([card])
        assert len(entries) == 1

    def test_blacklist_dbf_id(self):
        card = Card(dbf_id=1, guid="T1", set_id=1, tags={}, card_type=4)
        entries, _, bl = generate_entries([card], blacklist_dbf_ids={1})
        assert len(entries) == 0
        assert bl == 1

    def test_hero_variant(self):
        card = Card(dbf_id=1, guid="T1", set_id=1, tags={"202": 3}, card_type=3)
        entries, _, _ = generate_entries([card])
        assert len(entries) == 2
        assert entries[0]["outName"] == "1"
        assert entries[1]["outName"] == "1_hero"

    def test_bg_variant(self):
        card = Card(dbf_id=1, guid="T1", set_id=1, tags={"1440": 1}, card_type=4)
        entries, _, _ = generate_entries([card])
        assert len(entries) == 2
        assert any(e["outName"] == "1_bgs" for e in entries)

    def test_no_variant_default(self):
        card = Card(dbf_id=1, guid="T1", set_id=1, tags={}, card_type=4)
        entries, _, _ = generate_entries([card])
        assert len(entries) == 1
        assert entries[0]["outName"] == "1"


class TestCheckpointIO:
    def test_save_and_load(self, tmp_path):
        ck = tmp_path / "ck.toml"
        _save_checkpoint(ck, "v1", "hash1", "full",
                         {0, 1}, ["100"], [{"rendering": [], "unrendered": ["200"]}])

        data = _load_checkpoint(ck, "v1", "hash1", "full")
        assert data["completed"] == [0, 1]
        assert data["missing"] == ["100"]
        assert len(data["crash_retry"]) == 1
        assert data["crash_retry"][0]["unrendered"] == ["200"]

    def test_metadata_mismatch_version(self, tmp_path):
        ck = tmp_path / "ck.toml"
        _save_checkpoint(ck, "v1", "hash1", "full", {0}, [], [])
        assert _load_checkpoint(ck, "v2", "hash1", "full") == {}

    def test_metadata_mismatch_hash(self, tmp_path):
        ck = tmp_path / "ck.toml"
        _save_checkpoint(ck, "v1", "hash1", "full", {0}, [], [])
        assert _load_checkpoint(ck, "v1", "hash2", "full") == {}

    def test_metadata_mismatch_scope(self, tmp_path):
        ck = tmp_path / "ck.toml"
        _save_checkpoint(ck, "v1", "hash1", "full", {0}, [], [])
        assert _load_checkpoint(ck, "v1", "hash1", "incremental") == {}

    def test_missing_file(self, tmp_path):
        assert _load_checkpoint(tmp_path / "nonexistent.toml", "v1", "h1", "full") == {}


# ── BDD: Full export ────────────────────────────────────────────────────────

class TestFullExport:
    """Full export — all cards re-rendered, staging → current."""

    def test_all_batches_succeed(self, dirs, entries, game_root):
        """Given 3 batches, all succeed → staging contents → current, checkpoint deleted."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_mock_run_one_batch_success):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        # All 9 webp files in staging
        webps = list(staging.glob("*.webp"))
        assert len(webps) == 9

        # Checkpoint deleted (no rendering cards)
        assert not ck_path.exists()

    def test_checkpoint_saved_after_each_batch(self, dirs, entries, game_root):
        """Checkpoint is written progressively."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        completed_after = []
        orig_save = _save_checkpoint

        def _track_save(*args, **kw):
            completed_after.append(sorted(args[4]))  # completed is 5th positional arg
            return orig_save(*args, **kw)

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_mock_run_one_batch_success), \
             patch("src.pipeline.card_image.render._save_checkpoint",
                   side_effect=_track_save):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        # After 3 batches: completed = [0], [0,1], [0,1,2]
        assert completed_after == [[0], [0, 1], [0, 1, 2]]

    def test_resume_skips_completed(self, dirs, entries, game_root):
        """Given checkpoint with batch 0 completed, resume skips it."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        # Pre-populate staging with batch 0's output
        for e in entries[0]:
            (staging / f"{e['outName']}.webp").write_text("old")

        _write_checkpoint(ck_path, completed=[0])

        run_indices = []
        def _track_run(ents, idx, total, gr, sd, tr):
            run_indices.append(idx)
            for e in ents:
                (sd / f"{e['outName']}.webp").write_text("new")
            return len(ents), [], []

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_track_run):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        # Batch 0 skipped, 1 and 2 ran
        assert 0 not in run_indices
        assert 1 in run_indices
        assert 2 in run_indices


class TestFullExportCrash:
    """Full export crash handling — mid_batch, pre_checkpoint, convergence."""

    def test_mid_batch_crash_convergence(self, dirs, entries, game_root):
        """Batch 1 crashes mid-way → rendering split from unrendered → retry."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        call_count = [0]

        def _crash_then_ok(ents, idx, total, gr, sd, tr):
            call_count[0] += 1
            if call_count[0] == 2:  # batch 1 crashes (0-based idx=1)
                # First 2 cards rendered, last 1 = checkpoint residual
                (sd / f"{ents[0]['outName']}.webp").write_text("ok")
                (sd / f"{ents[1]['outName']}.webp").write_text("ok")
                # Simulate mid_batch_crash: card 2 was rendering → residual
                return 2, [ents[2]["outName"]], []  # 1 rendering, 0 unrendered
            else:
                for e in ents:
                    (sd / f"{e['outName']}.webp").write_text("ok")
                return len(ents), [], []

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_crash_then_ok):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        # 8 of 9 cards: rendering card (202) stays unrendered per spec
        webps = list(staging.glob("*.webp"))
        assert len(webps) == 8

        # Checkpoint preserved — rendering card tracked for manual investigation
        data = _load_checkpoint(ck_path, "1.0", "test_hash", "full")
        assert any("202" in cr["rendering"] for cr in data["crash_retry"])

    def test_pre_checkpoint_crash(self, dirs, entries, game_root):
        """Batch crashes before any checkpoint file → all unrendered → retry."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        call_count = [0]

        def _pre_ck_then_ok(ents, idx, total, gr, sd, tr):
            call_count[0] += 1
            if call_count[0] == 2:  # batch 1
                return 0, [], [e["outName"] for e in ents]  # all unrendered
            else:
                for e in ents:
                    (sd / f"{e['outName']}.webp").write_text("ok")
                return len(ents), [], []

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_pre_ck_then_ok):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        webps = list(staging.glob("*.webp"))
        assert len(webps) == 9

    def test_rendering_keeps_checkpoint(self, dirs, entries, game_root):
        """If rendering cards remain → checkpoint NOT deleted."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        call_count = [0]

        def _keep_rendering(ents, idx, total, gr, sd, tr):
            call_count[0] += 1
            if call_count[0] == 2:
                return 2, [ents[2]["outName"]], []
            for e in ents:
                (sd / f"{e['outName']}.webp").write_text("ok")
            return len(ents), [], []

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_keep_rendering):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        # Checkpoint preserved — has rendering cards
        assert ck_path.exists()
        data = _load_checkpoint(ck_path, "1.0", "test_hash", "full")
        assert any(cr["rendering"] for cr in data["crash_retry"])

    def test_missing_cards_no_crash(self, dirs, entries, game_root):
        """No crash but some cards fail → recorded in missing."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        call_count = [0]
        def _drop_last(ents, idx, total, gr, sd, tr):
            call_count[0] += 1
            collected = len(ents) - 1
            for e in ents[:collected]:
                (sd / f"{e['outName']}.webp").write_text("ok")
            return collected, [], []

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_drop_last):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        # 6 webp files (9 - 3 missing from 3 batches)
        webps = list(staging.glob("*.webp"))
        assert len(webps) == 6

        # Checkpoint preserved — missing cards need manual follow-up
        assert ck_path.exists()
        data = _load_checkpoint(ck_path, "1.0", "test_hash", "full")
        assert len(data["missing"]) == 3


# ── BDD: Incremental export ─────────────────────────────────────────────────

class TestIncrementalExport:
    """Incremental — only changed cards rendered, deleted cards move to previous/."""

    def test_only_changed_rendered(self, dirs, game_root):
        """Only 2 of 5 cards changed → only those 2 in staging."""
        staging = dirs / "staging"
        current = dirs / "current"
        ck_path = dirs / "checkpoint.toml"

        # Pre-populate current/ with existing cards
        for dbf_id in [10, 20, 30, 40, 50]:
            (current / f"{dbf_id}.webp").write_text("old")

        # Only 20 and 40 changed
        batch = [
            _make_entry(20), _make_entry(20, "20_hero"),
            _make_entry(40),
        ]

        with patch("src.pipeline.card_image.render._run_one_batch",
                   side_effect=_mock_run_one_batch_success):
            run_render_loop(
                [batch], game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="incremental",
            )

        # Only changed cards in staging
        staging_names = {p.stem for p in staging.glob("*.webp")}
        assert staging_names == {"20", "20_hero", "40"}
