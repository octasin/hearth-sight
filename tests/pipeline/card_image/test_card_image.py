"""BDD scenario tests for card_image pipeline — full/incremental export, checkpoint/resume.

Game interaction (run_one_batch, injection) is mocked. File I/O and convergence
logic run against tmp_path.
"""

import json
import os
import tomllib
import tomli_w
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from src.pipeline.card_image.main import step_finalize_dirs
from src.card_image.render import (
    split_batches,
    load_checkpoint,
    save_checkpoint,
    run_render_loop,
)
from src.card_image.entries import generate_entries, Card
import src.pipeline.card_image.main as _card_image_mod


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
                                 game_root, staging_dir, tracker, **kwargs):
    """Simulate successful batch: create all expected WebP files."""
    for e in entries:
        (staging_dir / f"{e['outName']}.webp").write_text("fake")
    return len(entries), [], []


def _mock_run_one_batch_missing(entries, batch_index, total_batches,
                                 game_root, staging_dir, tracker, **kwargs):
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
        save_checkpoint(ck, "v1", "hash1", "full",
                         {0, 1}, ["100"], [{"rendering": [], "unrendered": ["200"]}])

        data = load_checkpoint(ck, "v1", "hash1", "full")
        assert data["completed"] == [0, 1]
        assert data["missing"] == ["100"]
        assert len(data["crash_retry"]) == 1
        assert data["crash_retry"][0]["unrendered"] == ["200"]

    def test_metadata_mismatch_version(self, tmp_path):
        ck = tmp_path / "ck.toml"
        save_checkpoint(ck, "v1", "hash1", "full", {0}, [], [])
        assert load_checkpoint(ck, "v2", "hash1", "full") == {}

    def test_metadata_mismatch_hash(self, tmp_path):
        ck = tmp_path / "ck.toml"
        save_checkpoint(ck, "v1", "hash1", "full", {0}, [], [])
        assert load_checkpoint(ck, "v1", "hash2", "full") == {}

    def test_metadata_mismatch_scope(self, tmp_path):
        ck = tmp_path / "ck.toml"
        save_checkpoint(ck, "v1", "hash1", "full", {0}, [], [])
        assert load_checkpoint(ck, "v1", "hash1", "incremental") == {}

    def test_missing_file(self, tmp_path):
        assert load_checkpoint(tmp_path / "nonexistent.toml", "v1", "h1", "full") == {}


# ── BDD: Full export ────────────────────────────────────────────────────────

class TestFullExport:
    """Full export — all cards re-rendered, staging → current."""

    def test_all_batches_succeed(self, dirs, entries, game_root):
        """Given 3 batches, all succeed → staging contents → current, checkpoint deleted."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        with patch("src.card_image.render.run_one_batch",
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
        orig_save = save_checkpoint

        def _track_save(*args, **kw):
            completed_after.append(sorted(args[4]))  # completed is 5th positional arg
            return orig_save(*args, **kw)

        with patch("src.card_image.render.run_one_batch",
                   side_effect=_mock_run_one_batch_success), \
             patch("src.card_image.render.save_checkpoint",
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
        def _track_run(ents, idx, total, gr, sd, tr, **kwargs):
            run_indices.append(idx)
            for e in ents:
                (sd / f"{e['outName']}.webp").write_text("new")
            return len(ents), [], []

        with patch("src.card_image.render.run_one_batch",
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

    # ── helpers for run_one_batch-level crash tests ──

    def _fatal_tracker(self):
        import logging
        from src.infra.logging import ErrorTracker
        t = ErrorTracker(logging.getLogger("test"))
        t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
        return t

    def _crashed_proc(self, game_root, create_checkpoints=None):
        """Returns a factory for _launch_game mock. create_checkpoints:
        list[filename] → create checkpoints/ with files; [] → empty dir;
        None → don't create dir (startup_crash)."""
        def _factory(groot):
            m = MagicMock()
            m.returncode = 1
            m.pid = 99999
            if create_checkpoints is not None:
                export_dirs = list((groot / "export").iterdir())
                if export_dirs:
                    ck_dir = export_dirs[0] / "checkpoints"
                    ck_dir.mkdir(parents=True)
                    for fname in create_checkpoints:
                        (ck_dir / fname).write_text("")
            return m
        return _factory

    # ── tests ──

    def test_launch_failure_fatal(self, dirs, entries, game_root):
        from src.card_image.render import run_one_batch
        staging = dirs / "staging"
        with patch("src.card_image.render._launch_game", return_value=None):
            with pytest.raises(_Fatal):
                run_one_batch(entries[0], 0, 3, game_root, staging, self._fatal_tracker())

    def test_startup_crash_fatal(self, dirs, entries, game_root):
        """crashed, no checkpoints/ dir → startup_crash → fatal."""
        from src.card_image.render import run_one_batch
        staging = dirs / "staging"
        with patch("src.card_image.render._launch_game",
                   side_effect=self._crashed_proc(game_root, create_checkpoints=None)):
            with pytest.raises(_Fatal):
                run_one_batch(entries[0], 0, 3, game_root, staging, self._fatal_tracker())

    def test_mid_batch_crash_with_residuals(self, dirs, entries, game_root):
        """crashed, checkpoints/ has residual files → rendering + unrendered."""
        from src.card_image.render import run_one_batch
        staging = dirs / "staging"
        # entry outName is "100" → create residual file with matching name
        with patch("src.card_image.render._launch_game",
                   side_effect=self._crashed_proc(game_root, create_checkpoints=["100"])):
            collected, rendering, unrendered = run_one_batch(
                entries[0], 0, 3, game_root, staging, MagicMock())
        assert "100" in rendering
        # Other 2 entries in batch should be unrendered
        assert len(unrendered) == 2

    def test_pre_checkpoint_crash(self, dirs, entries, game_root):
        """crashed, checkpoints/ exists but empty → all unrendered."""
        from src.card_image.render import run_one_batch
        staging = dirs / "staging"
        with patch("src.card_image.render._launch_game",
                   side_effect=self._crashed_proc(game_root, create_checkpoints=[])):
            collected, rendering, unrendered = run_one_batch(
                entries[0], 0, 3, game_root, staging, MagicMock())
        assert rendering == []
        assert len(unrendered) == 3

    def test_timeout_fatal(self, dirs, entries, game_root):
        """Timeout waiting for game → fatal."""
        from src.card_image.render import run_one_batch
        staging = dirs / "staging"
        proc = MagicMock()
        proc.wait.side_effect = __import__('subprocess').TimeoutExpired("cmd", 600)
        with patch("src.card_image.render._launch_game", return_value=proc):
            with pytest.raises(_Fatal):
                run_one_batch(entries[0], 0, 3, game_root, staging, self._fatal_tracker())

    def test_wait_oserror_treated_as_crash(self, dirs, entries, game_root):
        """proc.wait() raises OSError → crashed=True → startup_crash → fatal."""
        from src.card_image.render import run_one_batch
        staging = dirs / "staging"
        proc = MagicMock()
        proc.wait.side_effect = OSError("process disappeared")
        with patch("src.card_image.render._launch_game", return_value=proc):
            with pytest.raises(_Fatal):
                run_one_batch(entries[0], 0, 3, game_root, staging, self._fatal_tracker())

    def test_normal_exit_with_missing_webps(self, dirs, entries, game_root):
        """rc == 0, but WebP files missing → recorded as missing."""
        from src.card_image.render import run_one_batch
        staging = dirs / "staging"
        proc = MagicMock()
        proc.returncode = 0
        # Game exits normally but no WebP files are produced (batch "failed silently")
        with patch("src.card_image.render._launch_game", return_value=proc):
            collected, rendering, unrendered = run_one_batch(
                entries[0], 0, 3, game_root, staging, MagicMock())
        assert collected == 0
        assert rendering == []
        # unrendered will be empty too — they go to _check_missing_webps which
        # returns missing list but doesn't populate unrendered on non-crashed path

    def test_mid_batch_crash_convergence(self, dirs, entries, game_root):
        """Batch 1 crashes mid-way → rendering split from unrendered → retry."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        call_count = [0]

        def _crash_then_ok(ents, idx, total, gr, sd, tr, **kwargs):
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

        with patch("src.card_image.render.run_one_batch",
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
        data = load_checkpoint(ck_path, "1.0", "test_hash", "full")
        assert any("202" in cr["rendering"] for cr in data["crash_retry"])

    def test_pre_checkpoint_crash(self, dirs, entries, game_root):
        """Batch crashes before any checkpoint file → all unrendered → retry."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        call_count = [0]

        def _pre_ck_then_ok(ents, idx, total, gr, sd, tr, **kwargs):
            call_count[0] += 1
            if call_count[0] == 2:  # batch 1
                return 0, [], [e["outName"] for e in ents]  # all unrendered
            else:
                for e in ents:
                    (sd / f"{e['outName']}.webp").write_text("ok")
                return len(ents), [], []

        with patch("src.card_image.render.run_one_batch",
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

        def _keep_rendering(ents, idx, total, gr, sd, tr, **kwargs):
            call_count[0] += 1
            if call_count[0] == 2:
                return 2, [ents[2]["outName"]], []
            for e in ents:
                (sd / f"{e['outName']}.webp").write_text("ok")
            return len(ents), [], []

        with patch("src.card_image.render.run_one_batch",
                   side_effect=_keep_rendering):
            run_render_loop(
                entries, game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="full",
            )

        # Checkpoint preserved — has rendering cards
        assert ck_path.exists()
        data = load_checkpoint(ck_path, "1.0", "test_hash", "full")
        assert any(cr["rendering"] for cr in data["crash_retry"])

    def test_missing_cards_no_crash(self, dirs, entries, game_root):
        """No crash but some cards fail → recorded in missing."""
        staging = dirs / "staging"
        ck_path = dirs / "checkpoint.toml"

        call_count = [0]
        def _drop_last(ents, idx, total, gr, sd, tr, **kwargs):
            call_count[0] += 1
            collected = len(ents) - 1
            for e in ents[:collected]:
                (sd / f"{e['outName']}.webp").write_text("ok")
            return collected, [], []

        with patch("src.card_image.render.run_one_batch",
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
        data = load_checkpoint(ck_path, "1.0", "test_hash", "full")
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

        with patch("src.card_image.render.run_one_batch",
                   side_effect=_mock_run_one_batch_success):
            run_render_loop(
                [batch], game_root, staging, MagicMock(),
                checkpoint_path=ck_path, version_name="1.0",
                core_hash="test_hash", scope="incremental",
            )

        # Only changed cards in staging
        staging_names = {p.stem for p in staging.glob("*.webp")}
        assert staging_names == {"20", "20_hero", "40"}


# ── step_finalize_dirs: 增 / 删 / 改 ────────────────────────────────

class TestFinalizeDirs:
    """step_finalize_dirs handles three operations: add, delete, modify."""

    @pytest.fixture
    def tracker(self):
        return MagicMock()

    @pytest.fixture(autouse=True)
    def _patch_paths(self, tmp_path, request):
        base = tmp_path / "card_images"
        for d in ["current", "staging", "previous"]:
            (base / d).mkdir(parents=True)
        with (
            patch.object(_card_image_mod, "CURRENT_DIR", base / "current"),
            patch.object(_card_image_mod, "STAGING_DIR", base / "staging"),
            patch.object(_card_image_mod, "PREVIOUS_DIR", base / "previous"),
        ):
            yield

    def _write_staging(self, tmp_path, *names):
        staging = tmp_path / "card_images" / "staging"
        for name in names:
            (staging / f"{name}.webp").write_text("new")

    def _write_current(self, tmp_path, *names):
        current = tmp_path / "card_images" / "current"
        for name in names:
            (current / f"{name}.webp").write_text("old")

    def _previous_names(self, tmp_path):
        previous = tmp_path / "card_images" / "previous"
        return {p.stem for p in previous.glob("*.webp")}

    def _current_names(self, tmp_path):
        current = tmp_path / "card_images" / "current"
        return {p.stem for p in current.glob("*.webp")}

    def test_add_new_card(self, tmp_path, tracker):
        """Added card: only in staging → moves to current."""
        self._write_staging(tmp_path, "10")

        step_finalize_dirs({10}, set(), tracker)

        assert self._current_names(tmp_path) == {"10"}
        assert self._previous_names(tmp_path) == set()

    def test_modify_existing_card(self, tmp_path, tracker):
        """Modified card: old in current → previous, new in staging → current."""
        self._write_current(tmp_path, "10")
        self._write_staging(tmp_path, "10")

        step_finalize_dirs({10}, set(), tracker)

        assert self._current_names(tmp_path) == {"10"}
        assert self._previous_names(tmp_path) == {"10"}

    def test_delete_card(self, tmp_path, tracker):
        """Deleted card: old in current → previous, nothing in staging."""
        self._write_current(tmp_path, "10")

        step_finalize_dirs(set(), {10}, tracker)

        assert self._current_names(tmp_path) == set()
        assert self._previous_names(tmp_path) == {"10"}

    def test_mixed_add_modify_delete(self, tmp_path, tracker):
        """10=new, 20=modified, 30=deleted."""
        self._write_current(tmp_path, "20", "30")
        self._write_staging(tmp_path, "10", "20")

        step_finalize_dirs({10, 20}, {30}, tracker)

        assert self._current_names(tmp_path) == {"10", "20"}
        assert self._previous_names(tmp_path) == {"20", "30"}

    def test_same_transition_rerun_preserves_previous(self, tmp_path, tracker):
        """Crash-rerun of the same transition must NOT overwrite previous/ copies.

        After a partial finalize (some staging files already moved into current/),
        a rerun would find the NEW image in current/ — skip-if-exists keeps the
        true old copy in previous/.
        """
        self._write_current(tmp_path, "10")
        (tmp_path / "card_images" / "current" / "10.webp").write_text("old")
        self._write_staging(tmp_path, "10")
        (tmp_path / "card_images" / "staging" / "10.webp").write_text("new")

        step_finalize_dirs({10}, set(), tracker, version_name="36.2.2")
        # Simulate crash aftermath: rerun finalize with empty staging (nothing new)
        step_finalize_dirs({10}, set(), tracker, version_name="36.2.2")

        prev = (tmp_path / "card_images" / "previous" / "10.webp").read_text()
        assert prev == "old", "rerun must keep the true old image in previous/"
        assert (tmp_path / "card_images" / "current" / "10.webp").read_text() == "new"

    def test_new_transition_rebuilds_previous(self, tmp_path, tracker):
        """A different transition clears stale previous/ copies and recopies."""
        self._write_current(tmp_path, "10")
        (tmp_path / "card_images" / "current" / "10.webp").write_text("old-1")
        self._write_staging(tmp_path, "10")
        (tmp_path / "card_images" / "staging" / "10.webp").write_text("new-1")

        step_finalize_dirs({10}, set(), tracker, version_name="36.2.0")

        # Next transition: current now holds new-1, which becomes the "old" of v2
        staging = tmp_path / "card_images" / "staging"
        staging.mkdir(parents=True, exist_ok=True)  # finalize rmdir'd it after phase 1
        (staging / "10.webp").write_text("new-2")
        step_finalize_dirs({10}, set(), tracker, version_name="36.2.2")

        prev = (tmp_path / "card_images" / "previous" / "10.webp").read_text()
        assert prev == "new-1", "new transition must rebuild previous from current"
        assert (tmp_path / "card_images" / "current" / "10.webp").read_text() == "new-2"

    def test_variant_suffixes_moved(self, tmp_path, tracker):
        """_hero and _bgs variants move with their base card."""
        self._write_current(tmp_path, "10", "10_hero", "10_bgs")
        self._write_staging(tmp_path, "10", "10_hero")

        step_finalize_dirs({10}, set(), tracker)

        assert self._current_names(tmp_path) == {"10", "10_hero"}
        # All old variants moved to previous
        assert "10" in self._previous_names(tmp_path)
        assert "10_hero" in self._previous_names(tmp_path)
        assert "10_bgs" in self._previous_names(tmp_path)


# ── detect_changes ─────────────────────────────────────────────────────

class TestDetectChanges:
    """Cross-version change detection: new cards, tags, text, name."""

    def _make_cursor(self, *fetchall_results):
        """Mock cursor that returns fetchall_results in sequence."""
        results_iter = iter(fetchall_results)
        cur = MagicMock()
        cur.fetchall.side_effect = lambda: next(results_iter)
        conn = MagicMock()
        conn.cursor.return_value.__enter__.return_value = cur
        return conn, cur

    def test_new_cards_detected(self):
        """dbf_id in current but not previous → changed."""
        from src.pipeline.card_image.scope import detect_changes
        conn, cur = self._make_cursor(
            [(3,)],   # EXCEPT: new cards
            [],       # tag value changed
            [],       # tag count changed
            [],       # export_text
            [],       # name
        )
        result = detect_changes(conn, 2, 1)
        assert result == {3}

    def test_tag_value_changed(self):
        """Same (dbf_id, tag_id), different tag_value → changed."""
        from src.pipeline.card_image.scope import detect_changes
        conn, cur = self._make_cursor(
            [], [(5,)], [], [], [],
        )
        result = detect_changes(conn, 2, 1)
        assert result == {5}

    def test_tag_count_changed(self):
        """Different count of tags for same dbf_id → changed."""
        from src.pipeline.card_image.scope import detect_changes
        conn, cur = self._make_cursor(
            [], [], [(7,)], [], [],
        )
        result = detect_changes(conn, 2, 1)
        assert result == {7}

    def test_export_text_changed(self):
        """Same locale, different export_text → changed."""
        from src.pipeline.card_image.scope import detect_changes
        conn, cur = self._make_cursor(
            [], [], [], [(10,)], [],
        )
        result = detect_changes(conn, 2, 1)
        assert result == {10}

    def test_name_changed(self):
        """Different name in card_raw locale_text → changed."""
        from src.pipeline.card_image.scope import detect_changes
        conn, cur = self._make_cursor(
            [], [], [], [], [(12,)],
        )
        result = detect_changes(conn, 2, 1)
        assert result == {12}

    def test_no_changes_returns_empty(self):
        """All queries return empty → no changes."""
        from src.pipeline.card_image.scope import detect_changes
        conn, cur = self._make_cursor([], [], [], [], [])
        result = detect_changes(conn, 2, 1)
        assert result == set()

    def test_combines_all_aspects(self):
        """Changes from multiple aspects are unioned."""
        from src.pipeline.card_image.scope import detect_changes
        conn, cur = self._make_cursor(
            [(1,)],    # new card 1
            [(2,)],    # tag changed on card 2
            [(3,)],    # tag count on card 3
            [(4,)],    # export_text on card 4
            [(5,)],    # name on card 5
        )
        result = detect_changes(conn, 2, 1)
        assert result == {1, 2, 3, 4, 5}


# ── _check_disk_space ──────────────────────────────────────────────────

class _Fatal(Exception):
    """Used by TestCheckDiskSpace to catch fatal()."""
    pass


class TestCheckDiskSpace:
    def _mock_usage(self, free_gb):
        m = MagicMock()
        m.free = free_gb * (1024 ** 3)
        m.total = 500 * (1024 ** 3)
        m.used = m.total - m.free
        return m

    def _tracker(self, fatal_raises=False):
        import logging
        from src.infra.logging import ErrorTracker
        t = ErrorTracker(logging.getLogger("test"))
        if fatal_raises:
            t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
        return t

    def _run(self, tmp_path, free_gb, n_entries, current_files=(), env="", fatal_raises=False):
        """隔离 ARTIFACTS/CURRENT_DIR/disk_usage 后调 _check_disk_space。

        env="" 模拟未设置（空值视同未设）；current_files=[(name, size_bytes)]。
        """
        from contextlib import ExitStack
        current = tmp_path / "current"
        current.mkdir(exist_ok=True)
        for name, size in current_files:
            (current / name).write_bytes(b"x" * size)
        with ExitStack() as st:
            st.enter_context(patch.object(_card_image_mod, "ARTIFACTS", tmp_path))
            st.enter_context(patch.object(_card_image_mod, "CURRENT_DIR", current))
            st.enter_context(patch("shutil.disk_usage", return_value=self._mock_usage(free_gb)))
            st.enter_context(patch.dict("os.environ", {"CARD_IMAGE_MIN_FREE_GB": env}))
            _card_image_mod._check_disk_space(self._tracker(fatal_raises), n_entries)

    def test_passes_when_enough_space(self, tmp_path):
        # 空 current/（fallback 均值）+ 小批量 → 阈值落回下限 10 GB
        self._run(tmp_path, free_gb=50, n_entries=10)

    def test_fatal_when_insufficient_space(self, tmp_path):
        with pytest.raises(_Fatal):
            self._run(tmp_path, free_gb=2, n_entries=10, fatal_raises=True)

    def test_dynamic_threshold_measured_from_current(self, tmp_path):
        # current/ 2 文件 × 1 MiB → avg 1 MiB；entries=20000 →
        # need = 1.1 × (2×20000 + 2) MiB ≈ 42.9 GB > 下限 10 → 阈值即动态值
        files = [("a.webp", 1024 ** 2), ("b.webp", 1024 ** 2)]
        with pytest.raises(_Fatal):
            self._run(tmp_path, free_gb=20, n_entries=20000,
                      current_files=files, fatal_raises=True)
        self._run(tmp_path, free_gb=50, n_entries=20000, current_files=files)

    def test_env_override_beats_computed(self, tmp_path):
        # 同上配置计算值 ≈ 42.9 GB，但 env=5 绝对覆盖 → 6 GB 也过
        files = [("a.webp", 1024 ** 2), ("b.webp", 1024 ** 2)]
        self._run(tmp_path, free_gb=6, n_entries=20000, current_files=files, env="5")


# ── step_collect_dbf_ids（full 路径幽灵检测）─────────────────────────────


class TestCollectDbfFullGhosts:
    def _mock_conn(self, dbf_ids):
        cur = MagicMock()
        cur.fetchall.return_value = [(d,) for d in dbf_ids]
        cur.__enter__.return_value = cur
        conn = MagicMock()
        conn.cursor.return_value = cur
        return conn

    def _tracker(self):
        import logging
        from src.infra.logging import ErrorTracker
        return ErrorTracker(logging.getLogger("test"))

    def _run(self, tmp_path, dbf_ids, current_files):
        current = tmp_path / "current"
        current.mkdir(exist_ok=True)
        for name in current_files:
            (current / name).write_bytes(b"x")
        with patch.object(_card_image_mod, "CURRENT_DIR", current):
            return _card_image_mod.step_collect_dbf_ids(
                self._mock_conn(dbf_ids), 1, "full", None, self._tracker())

    def test_ghosts_detected_from_disk(self, tmp_path):
        # current 有 100(+bgs 变体)/101/102；新版卡集 100/101/102/104
        # → 幽灵 = {103}；104 无文件不算任何东西；变体归并到同一 dbf
        files = ["100.webp", "100_bgs.webp", "101.webp", "103.webp", "103_hero.webp"]
        dbf_ids, deleted = self._run(tmp_path, [100, 101, 102, 104], files)
        assert dbf_ids == [100, 101, 102, 104]
        assert deleted == {103}

    def test_empty_current_no_deleted(self, tmp_path):
        dbf_ids, deleted = self._run(tmp_path, [100, 101], [])
        assert dbf_ids == [100, 101]
        assert deleted == set()

    def test_non_numeric_names_not_ghosts(self, tmp_path):
        # 无法解析为 dbf 的文件名不当作幽灵（保守：不删看不懂的东西）
        dbf_ids, deleted = self._run(tmp_path, [100], ["100.webp", "thumb.webp"])
        assert deleted == set()

    def test_blacklisted_card_is_not_ghost(self, tmp_path):
        # 黑名单卡在 dbf_ids（entries 稍后才过滤）→ 旧图保留，不是幽灵
        dbf_ids, deleted = self._run(tmp_path, [100, 105], ["100.webp", "105.webp"])
        assert deleted == set()


# ── _check_required_columns ─────────────────────────────────────────────


class TestCheckRequiredColumns:
    def _mock_conn(self, columns):
        """Build a mock PG connection returning given column names from information_schema."""
        cur = MagicMock()
        cur.fetchall.return_value = [(c,) for c in columns]
        cur.__enter__.return_value = cur
        conn = MagicMock()
        conn.cursor.return_value = cur
        return conn

    def _tracker(self):
        import logging
        from src.infra.logging import ErrorTracker
        t = ErrorTracker(logging.getLogger("test"))
        t.fatal = lambda *a, **kw: (_ for _ in ()).throw(_Fatal(*a, **kw))
        return t

    def test_pass_when_both_columns_exist(self):
        conn = self._mock_conn(["m_name", "m_noteminiguid"])
        _card_image_mod._check_required_columns(conn, self._tracker())
        # No exception = pass

    def test_fatal_when_m_name_missing(self):
        conn = self._mock_conn(["m_noteminiguid"])
        with pytest.raises(_Fatal):
            _card_image_mod._check_required_columns(conn, self._tracker())

    def test_fatal_when_m_noteminiguid_missing(self):
        conn = self._mock_conn(["m_name"])
        with pytest.raises(_Fatal):
            _card_image_mod._check_required_columns(conn, self._tracker())

    def test_fatal_when_both_missing(self):
        conn = self._mock_conn(["m_id", "set_id"])
        with pytest.raises(_Fatal):
            _card_image_mod._check_required_columns(conn, self._tracker())
