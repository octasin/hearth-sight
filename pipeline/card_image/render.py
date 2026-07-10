"""Game interaction — injection, rendering, crash recovery, WebP conversion."""

import json
import os
import shutil
import subprocess
import time
import tomllib
from pathlib import Path

from .convert import convert_batch_to_webp

# ── Constants ─────────────────────────────────────────────────────────────────

BATCH_SIZE = 1000
BATCH_INTERVAL = 10       # seconds between batches
GAME_TIMEOUT = 600        # seconds (10 minutes)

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
    """Verify expected PNGs exist (game output, before WebP conversion). Returns count of missing files."""
    missing = 0
    for e in entries:
        expected_png = current_dir / f"{e['outName']}.png"
        if not expected_png.exists():
            tracker.error(f"Expected PNG missing: {e['outName']}.png")
            missing += 1
    return missing


def _run_one_batch(entries, batch_index, total_batches, game_root, current_dir, tracker):
    """Execute one batch: write JSON → launch game → collect PNGs → detect crashes.
    Returns (collected_count, suspects)."""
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

    tracker.info(f"Batch {batch_index + 1}: collected {collected} images")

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
    """Copy Player.log to logs/pipeline/ for post-mortem diagnostics."""
    from src.infra.paths import paths
    log_dir = paths.root() / "logs" / "pipeline"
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
    """Execute all batches. Returns total number of images collected.

    If checkpoint_path is given, loads completed batches and skips them.
    Checkpoint is updated after each fully-successful batch (atomic write).
    When a batch crashes, all cards in the batch are logged as suspects for
    manual investigation.
    """
    total_collected = 0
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

        # Convert this batch's PNGs to WebP immediately
        if collected > 0:
            outnames = [e["outName"] for e in batch]
            webp_count = convert_batch_to_webp(current_dir, outnames, tracker.logger)
            tracker.info(f"Batch {i + 1}: converted {webp_count} images to WebP")

        if suspects:
            _log_batch_suspects(batch, i, len(batches), suspects, tracker)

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

    return total_collected


def _log_batch_suspects(batch, batch_index, total_batches, suspects, tracker):
    """Log detailed suspect information for a crashed batch.

    Records the full card list of the batch and the specific suspect cards,
    so Claude can investigate the crash context later.
    """
    batch_label = f"Batch {batch_index + 1}/{total_batches}"
    tracker.error(
        f"{batch_label}: {len(suspects)} suspects — manual investigation needed"
    )

    # Full card list for context
    card_list = [
        f"  dbf_id={e['dbf_id']} cardID={e['cardID']} outName={e['outName']}"
        for e in batch
    ]
    tracker.info(f"{batch_label} full card list ({len(batch)} cards):\n" + "\n".join(card_list))

    # Specific suspects
    suspect_list = [
        f"  dbf_id={s.get('dbf_id', '?')} cardID={s['cardID']} outName={s.get('outName', '?')}"
        for s in suspects
    ]
    tracker.info(f"{batch_label} suspect cards ({len(suspects)}):\n" + "\n".join(suspect_list))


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
