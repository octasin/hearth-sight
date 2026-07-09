"""Game interaction — injection, rendering, crash recovery."""

import json
import os
import shutil
import subprocess
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

# ── Constants ─────────────────────────────────────────────────────────────────

BATCH_SIZE = 1000
BATCH_INTERVAL = 10       # seconds between batches
GAME_TIMEOUT = 600        # seconds (10 minutes)
MAX_BINARY_RESTARTS = 10
CONSECUTIVE_FAILURE_BREAKER = 3

PLAYER_LOG = Path(os.environ.get("USERPROFILE", "")) / "AppData" / "LocalLow" / "Blizzard Entertainment" / "Hearthstone" / "Player.log"


# ── Injection ─────────────────────────────────────────────────────────────────

def _get_dll_path(game_root):
    return game_root / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"


def check_injection(dll_path):
    """Return True if DLL already contains AlphaTool (binary scan)."""
    try:
        with open(dll_path, "rb") as f:
            return b"A\x00l\x00p\x00h\x00a\x00T\x00o\x00o\x00l\x00" in f.read()
    except OSError:
        return False


def run_injection(game_root, tracker):
    """Deploy AlphaToolRuntime.dll and run injector.exe to patch game DLL.

    1. Copy AlphaToolRuntime.dll to game root (Bootstrap loads it at runtime)
    2. Run injector.exe --verbose <gameDLL> to inject Bootstrap IL

    Fatals on failure.
    """
    from src.infra.paths import paths
    root = paths.root()
    injector_exe = root / "tools" / "bin" / "injector.exe"
    runtime_dll = (
        root / "tools" / "src" / "AlphaToolRuntime"
        / "bin" / "Release" / "netstandard2.0" / "AlphaToolRuntime.dll"
    )

    if not injector_exe.exists():
        tracker.fatal(
            f"injector.exe not found: {injector_exe}", "card_image 失败",
            f"缺少注入工具: {injector_exe}",
        )

    if not runtime_dll.exists():
        tracker.fatal(
            f"AlphaToolRuntime.dll not found: {runtime_dll}",
            "card_image 失败",
            "AlphaToolRuntime.dll 不存在，请先编译 tools/src/AlphaToolRuntime",
        )

    game_dll = _get_dll_path(game_root)

    # Deploy AlphaToolRuntime.dll to game root
    dest = Path(game_root) / "AlphaToolRuntime.dll"
    shutil.copy2(runtime_dll, dest)
    tracker.info(f"AlphaToolRuntime.dll deployed to {dest}")

    tracker.info(f"Running injector: {injector_exe}")
    result = subprocess.run(
        [str(injector_exe), "--verbose", str(game_dll)],
        capture_output=True, text=True, timeout=60,
    )

    if result.stdout:
        for line in result.stdout.strip().splitlines():
            tracker.info(f"[injector] {line}")
    if result.stderr:
        for line in result.stderr.strip().splitlines():
            tracker.info(f"[injector] {line}")

    if result.returncode != 0:
        tracker.fatal(
            f"injector.exe failed with exit code {result.returncode}",
            "card_image 失败",
        )


# ── Batching ──────────────────────────────────────────────────────────────────

def split_batches(entries):
    """Split entries into batches ≤ BATCH_SIZE, keeping same-card variants together."""
    if len(entries) <= BATCH_SIZE:
        return [entries]

    # Group by dbf_id
    groups = {}
    order = []
    for e in entries:
        key = str(e["dbf_id"])
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(e)

    # Build batches without splitting groups
    batches = []
    current = []
    current_size = 0

    for key in order:
        group = groups[key]
        group_size = len(group)

        if current_size + group_size > BATCH_SIZE and current_size > 0:
            batches.append(current)
            current = []
            current_size = 0

        current.extend(group)
        current_size += group_size

    if current:
        batches.append(current)

    return batches


# ── Game launch ───────────────────────────────────────────────────────────────

def _kill_process_tree(proc):
    """Kill a process and all its children on Windows.

    proc.kill() only terminates the immediate process. Hearthstone spawns
    Unity subprocesses that survive the parent's death and become orphans.
    taskkill /T kills the entire tree.
    """
    try:
        proc.kill()
    except Exception:
        pass
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            capture_output=True, timeout=15,
        )
    except Exception:
        pass


def _launch_game(game_root):
    """Launch Hearthstone.exe -offline -launch -autoexport -export-delay 10. Returns Popen or None."""
    exe = str(game_root / "Hearthstone.exe")
    try:
        return subprocess.Popen(
            [exe, "-offline", "-launch", "-autoexport", "-export-delay", "10"],
            cwd=str(game_root),
        )
    except Exception:
        return None


# ── Single batch execution ────────────────────────────────────────────────────

def _detect_crash_suspects(entries, checkpoints_dir, batch_index):
    """Analyze checkpoint residuals to find crash suspects. Returns list of suspect dicts."""
    if not checkpoints_dir.exists():
        return [{"cardID": e["cardID"], "dbf_id": e["dbf_id"], "outName": e["outName"]}
                for e in entries], "startup_crash"

    residual_files = [
        p.name for p in checkpoints_dir.iterdir()
        if p.is_file() and not p.name.startswith(".")
    ]
    if residual_files:
        entry_by_outname = {e["outName"]: e for e in entries}
        suspects = []
        for fname in residual_files:
            if fname in entry_by_outname:
                e = entry_by_outname[fname]
                suspects.append({
                    "cardID": e["cardID"], "dbf_id": e["dbf_id"], "outName": e["outName"],
                })
        return suspects, "mid_batch_crash"

    # No checkpoint residuals but crashed → batch died before first card
    return [{"cardID": e["cardID"], "dbf_id": e["dbf_id"], "outName": e["outName"]}
            for e in entries], "pre_checkpoint_crash"


def _check_missing_pngs(entries, current_dir, tracker):
    """Verify expected PNGs exist. Returns count of missing files."""
    missing = 0
    for e in entries:
        expected_png = current_dir / f"{e['outName']}.png"
        if not expected_png.exists():
            tracker.error(f"Expected PNG missing: {e['outName']}.png")
            missing += 1
    return missing


def _run_one_batch(entries, batch_index, total_batches, game_root, current_dir, tracker):
    """Execute one batch: write JSON → launch game → collect PNGs → detect crashes.
    Returns (png_count, suspects)."""
    export_dir = game_root / "export"
    json_path = game_root / "change_card.json"

    current_dir.mkdir(parents=True, exist_ok=True)
    entries[-1]["waitTime"] = 5

    try:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False)
    except OSError as e:
        tracker.error(f"Failed to write change_card.json: {e}")
        return 0, []

    tracker.info(f"Batch {batch_index + 1}/{total_batches}: {len(entries)} entries, launching game...")

    proc = _launch_game(game_root)
    if proc is None:
        tracker.error(f"Batch {batch_index + 1}: game launch failed")
        if json_path.exists():
            json_path.unlink()
        return 0, []

    crashed = False
    try:
        proc.wait(timeout=GAME_TIMEOUT)
        rc = proc.returncode
        tracker.info(f"Game exited, rc={rc}")
        crashed = (rc != 0)
    except subprocess.TimeoutExpired:
        tracker.info(f"Batch {batch_index + 1}: game timed out after {GAME_TIMEOUT}s")
        _kill_process_tree(proc)
        crashed = False
    except Exception as e:
        tracker.error(f"Batch {batch_index + 1}: error waiting for game: {e}")
        _kill_process_tree(proc)
        crashed = True

    collected = 0
    if export_dir.exists():
        for png in export_dir.glob("*.png"):
            dest = current_dir / png.name
            try:
                shutil.move(str(png), str(dest))
                collected += 1
            except OSError as e:
                tracker.error(f"Failed to move {png.name}: {e}")

    tracker.info(f"Batch {batch_index + 1}: collected {collected} PNGs")

    suspects = []
    if crashed:
        suspects, crash_kind = _detect_crash_suspects(
            entries, export_dir / "checkpoints", batch_index,
        )
        tracker.info(f"Batch {batch_index + 1}: CRASH ({crash_kind}) — {len(suspects)} suspects")

    missing_count = _check_missing_pngs(entries, current_dir, tracker)

    if missing_count > 0 or crashed:
        _preserve_player_log(batch_index, missing_count, crashed, tracker)

    if json_path.exists():
        json_path.unlink()

    return collected, suspects


def _preserve_player_log(batch_index, missing_count, crashed, tracker):
    """Copy Player.log to store/logs/assets/ for post-mortem diagnostics."""
    from src.infra.paths import paths
    log_dir = paths.root() / "store" / "logs" / "assets"
    log_dir.mkdir(parents=True, exist_ok=True)

    tag = "crash" if crashed else f"missing{missing_count}"
    dest_name = f"player_batch_{batch_index + 1}_{tag}.log"
    dest = log_dir / dest_name

    try:
        if PLAYER_LOG.exists():
            shutil.copy2(PLAYER_LOG, dest)
            tracker.info(f"Player.log preserved → {dest_name}")
        else:
            tracker.info(f"Player.log not found at {PLAYER_LOG} — nothing to preserve")
    except OSError as e:
        tracker.error(f"Failed to preserve Player.log: {e}")


def _load_checkpoint(ck_path, version_name):
    """Return set of completed batch indices (0-based), or empty set."""
    try:
        with open(ck_path, "rb") as f:
            data = tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError, OSError):
        return set()

    if data.get("version_name") != version_name:
        return set()

    return set(data.get("completed", []))


def _save_checkpoint(ck_path, version_name, completed):
    """Atomically write checkpoint — tmp + replace to survive blue screen."""
    import tomli_w
    data = {"version_name": version_name, "completed": sorted(completed)}
    tmp = ck_path.with_suffix(".tmp")
    ck_path.parent.mkdir(parents=True, exist_ok=True)
    with open(tmp, "wb") as f:
        tomli_w.dump(data, f)
    os.replace(tmp, ck_path)


# ── Render loop ───────────────────────────────────────────────────────────────

def run_render_loop(batches, game_root, current_dir, tracker,
                    blacklist_entries=None, checkpoint_path=None, version_name=None):
    """Execute all batches. Returns (total_pngs, all_suspects).

    If checkpoint_path is given, loads completed batches and skips them.
    Checkpoint is updated after each fully-successful batch (atomic write).
    """
    total_collected = 0
    all_suspects = []
    export_dir = game_root / "export"

    # Resume support
    completed = set()
    if checkpoint_path is not None and version_name:
        completed = _load_checkpoint(checkpoint_path, version_name)

    if completed:
        tracker.info(f"Resuming: {len(completed)}/{len(batches)} batches already completed")

    for i, batch in enumerate(batches):
        if i in completed:
            tracker.info(f"Batch {i + 1}/{len(batches)}: SKIP (already completed)")
            continue

        # Clean export from previous batch
        if export_dir.exists():
            shutil.rmtree(export_dir)

        # Sync blacklist to game directory
        _sync_blacklist_to_game(blacklist_entries or {}, game_root)

        collected, suspects = _run_one_batch(
            batch, i, len(batches), game_root, current_dir, tracker,
        )
        total_collected += collected
        if suspects:
            all_suspects.extend(suspects)

        # Clean up batch files
        json_path = game_root / "change_card.json"
        if json_path.exists():
            json_path.unlink()
        bl_path = game_root / "render_blacklist.txt"
        if bl_path.exists():
            bl_path.unlink()

        # Checkpoint if batch fully succeeded
        batch_ok = (collected == len(batch) and len(suspects) == 0)
        if batch_ok and checkpoint_path is not None and version_name:
            completed.add(i)
            _save_checkpoint(checkpoint_path, version_name, completed)

        is_last = (i == len(batches) - 1)
        if not is_last:
            tracker.info(f"Waiting {BATCH_INTERVAL}s before next batch...")
            time.sleep(BATCH_INTERVAL)

    # Clean up checkpoint on full completion
    if checkpoint_path is not None and checkpoint_path.exists():
        try:
            checkpoint_path.unlink()
        except OSError:
            pass

    # Final cleanup
    if export_dir.exists():
        shutil.rmtree(export_dir)

    return total_collected, all_suspects


# ── Phase 2: Binary search verification ───────────────────────────────────────

def _handle_nocheckpoint_retry(group, game_root, tracker, consecutive_failures,
                                version_name, still_suspect):
    """Handle no_checkpoint: retry once, then circuit-break or mark suspect.

    Returns (new_suspects, should_skip) where should_skip=True means caller
    moves to next group without further processing.
    """
    if consecutive_failures + 1 >= CONSECUTIVE_FAILURE_BREAKER:
        tracker.error(f"Phase 2: {CONSECUTIVE_FAILURE_BREAKER} consecutive "
                      f"no_checkpoint failures — circuit breaker tripped")
        _mark_as_suspect(group, still_suspect, version_name)
        return [], "circuit_break"

    tracker.info(f"Suspect test no_checkpoint ({consecutive_failures + 1} consecutive) — retrying")
    status2, new_suspects2 = _run_suspect_test(group, game_root, tracker)
    if status2 == "passed":
        tracker.info(f"Group of {len(group)} suspects passed on retry — cleared")
        return [], "passed"
    elif status2 == "crashed" and new_suspects2:
        return new_suspects2, "crashed"
    else:
        _mark_as_suspect(group, still_suspect, version_name)
        return [], "suspect"


def _handle_crashed_group(group, new_suspects, confirmed, still_suspect, work_queue,
                           version_name):
    """Handle crashed group: single suspect → confirm; multiple → binary split."""
    if len(new_suspects) == 0:
        _mark_as_suspect(group, still_suspect, version_name)
        return 0

    if len(new_suspects) == 1:
        culprit = new_suspects[0]
        tracker.info(f"CONFIRMED crash culprit: {culprit['cardID']} "
                     f"(dbf_id={culprit.get('dbf_id', 0)})")
        confirmed.append(_make_blacklist_entry(culprit, "confirmed", version_name))
        suspect_outnames = {s["outName"] for s in new_suspects}
        return sum(1 for e in group if e["outName"] not in suspect_outnames)

    # Multiple suspects → split in half
    mid = max(len(new_suspects) // 2, 1)
    left, right = new_suspects[:mid], new_suspects[mid:]
    if left:
        work_queue.append(left)
    if right:
        work_queue.append(right)
    return 0


def _make_minimal_entry(card_id, out_name, dbf_id=0):
    """Create a minimal no-op render entry for suspect testing."""
    return {
        "cardID": card_id,
        "premium": "GOLDEN",
        "width": 512,
        "height": 707,
        "dynamic": False,
        "noChange": True,
        "export": True,
        "folder": "export",
        "waitTime": 0.1,
        "useHeroStyle": False,
        "useBattlegroundsStyle": False,
        "outName": str(out_name),
        "tags": {},
        "dbf_id": dbf_id,
    }


def _run_suspect_test(suspect_entries, game_root, tracker):
    """Run a single test batch for suspect verification.

    Returns (status, new_suspects) where status is "passed", "crashed", or "no_checkpoint".
    """
    export_dir = game_root / "export"
    json_path = game_root / "change_card.json"

    if export_dir.exists():
        shutil.rmtree(export_dir)

    if len(suspect_entries) > 0:
        suspect_entries[-1]["waitTime"] = 5

    try:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(suspect_entries, f, ensure_ascii=False)
    except OSError as e:
        tracker.error(f"Failed to write suspect test JSON: {e}")
        return "no_checkpoint", []

    tracker.info(f"Testing {len(suspect_entries)} suspects...")

    proc = _launch_game(game_root)
    if proc is None:
        tracker.error("Suspect test: game launch failed")
        return "no_checkpoint", []

    crashed = False
    was_timeout = False
    try:
        proc.wait(timeout=GAME_TIMEOUT)
        rc = proc.returncode
        crashed = (rc != 0)
    except subprocess.TimeoutExpired:
        _kill_process_tree(proc)
        was_timeout = True

    if json_path.exists():
        json_path.unlink()

    if was_timeout:
        if export_dir.exists():
            shutil.rmtree(export_dir)
        return "no_checkpoint", []

    checkpoints_dir = export_dir / "checkpoints"
    new_suspects = []
    if crashed and checkpoints_dir.exists():
        residual_files = [
            p.name for p in checkpoints_dir.iterdir()
            if p.is_file() and not p.name.startswith(".")
        ]
        if residual_files:
            entry_by_outname = {e["outName"]: e for e in suspect_entries}
            for fname in residual_files:
                if fname in entry_by_outname:
                    new_suspects.append(entry_by_outname[fname])
            if export_dir.exists():
                shutil.rmtree(export_dir)
            return "crashed", new_suspects

    if export_dir.exists():
        shutil.rmtree(export_dir)

    if crashed and not new_suspects:
        return "no_checkpoint", []

    return "passed", []


def binary_verify(suspects, game_root, tracker, version_name):
    """Binary-search verification of crash suspects.

    Returns (confirmed, still_suspect) — two lists of blacklist-ready dicts.
    """
    if not suspects:
        return [], []

    # Deduplicate by cardID
    seen = {}
    for s in suspects:
        cid = s["cardID"]
        if cid not in seen:
            seen[cid] = s
    unique = list(seen.values())

    tracker.info(f"Phase 2: binary-verifying {len(unique)} unique suspects "
                 f"(max {MAX_BINARY_RESTARTS} game restarts)")

    confirmed = []
    still_suspect = []
    cleared = 0

    work_queue = [[_make_minimal_entry(s["cardID"], s["outName"], s.get("dbf_id", 0))
                   for s in unique]]
    restart_count = 0
    consecutive_failures = 0

    while work_queue and restart_count < MAX_BINARY_RESTARTS:
        group = work_queue.pop(0)
        restart_count += 1

        status, new_suspects = _run_suspect_test(group, game_root, tracker)

        if status == "passed":
            cleared += len(group)
            consecutive_failures = 0
            tracker.info(f"Group of {len(group)} suspects all passed — cleared")
            continue

        if status == "no_checkpoint":
            new_suspects, resolution = _handle_nocheckpoint_retry(
                group, game_root, tracker, consecutive_failures, version_name, still_suspect,
            )
            if resolution == "circuit_break":
                for g in work_queue:
                    _mark_as_suspect(g, still_suspect, version_name)
                work_queue.clear()
                break
            elif resolution == "passed":
                cleared += len(group)
                consecutive_failures = 0
                continue
            elif resolution == "suspect":
                continue
            # resolution == "crashed" → fall through to crashed handling below

        # "crashed" status
        consecutive_failures += 1
        cleared += _handle_crashed_group(
            group, new_suspects, confirmed, still_suspect, work_queue, version_name,
        )
        if len(new_suspects) == 1:
            consecutive_failures = 0

    if restart_count >= MAX_BINARY_RESTARTS:
        tracker.error(f"Phase 2: exceeded max game restarts ({MAX_BINARY_RESTARTS})")
        for group in work_queue:
            _mark_as_suspect(group, still_suspect, version_name)

    tracker.info(f"Phase 2 complete: confirmed={len(confirmed)}, "
                 f"still_suspect={len(still_suspect)}, cleared={cleared}")
    return confirmed, still_suspect


def _mark_as_suspect(entries, target, version_name):
    for e in entries:
        target.append(_make_blacklist_entry(e, "suspect", version_name))


def _make_blacklist_entry(entry, status, version_name):
    return {
        "cardID": entry["cardID"],
        "dbf_id": entry.get("dbf_id", 0),
        "status": status,
        "reason": "native_crash",
        "discovered_version": version_name,
        "discovered_at": datetime.now(timezone.utc).isoformat(),
    }


# ── Blacklist I/O ─────────────────────────────────────────────────────────────

def load_blacklist(path, version_name=None):
    """Load render_blacklist.toml, return dict of {cardID: entry}.

    If version_name is provided, stale entries (different version) are cleared
    and the file is rewritten.
    """
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError, OSError):
        return {}

    raw = data.get("entries", [])
    if not raw:
        return {}

    entries = {}
    for e in raw:
        if "cardID" in e:
            entries[e["cardID"]] = e

    if version_name and entries:
        stale = [
            cid for cid, e in entries.items()
            if e.get("discovered_version") != version_name
        ]
        if stale:
            for cid in stale:
                del entries[cid]
            save_blacklist(path, list(entries.values()))

    return entries


def save_blacklist(path, entries):
    """Save render blacklist entries to TOML file."""
    import tomli_w

    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"version": 1, "entries": entries}
    with open(path, "wb") as f:
        tomli_w.dump(data, f)


def _sync_blacklist_to_game(blacklist_entries, game_root):
    """Write confirmed blacklist cards as render_blacklist.txt to game dir."""
    confirmed = [
        cid for cid, e in blacklist_entries.items()
        if e.get("status") == "confirmed"
    ]
    if not confirmed:
        return
    path = game_root / "render_blacklist.txt"
    with open(path, "w", encoding="utf-8") as f:
        for cid in sorted(confirmed):
            f.write(f"{cid}\n")
