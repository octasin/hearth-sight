"""Game interaction — injection, rendering, crash recovery."""

import json
import logging
import os
import secrets
import shutil
import subprocess
import time
import tomllib
from collections import namedtuple
from datetime import datetime
from pathlib import Path

from src.infra.paths import paths

_log = logging.getLogger(__name__)


# ── Constants ─────────────────────────────────────────────────────────────────

BATCH_SIZE = 1000
BATCH_INTERVAL = 10       # seconds between batches
GAME_TIMEOUT = 1800       # seconds (30 minutes)

PLAYER_LOG = Path(os.environ.get("USERPROFILE", "")) / "AppData" / "LocalLow" / "Blizzard Entertainment" / "Hearthstone" / "Player.log"
PLAYER_PREV_LOG = Path(os.environ.get("USERPROFILE", "")) / "AppData" / "LocalLow" / "Blizzard Entertainment" / "Hearthstone" / "Player-prev.log"


# ── Injection ─────────────────────────────────────────────────────────────────

def _get_dll_path(game_root):
    return game_root / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"


def check_injection(dll_path):
    """Return True if DLL is already injected (delegates to injector.exe --verify).

    Does NOT catch exceptions — timeout / exe not found / OSError are
    infrastructure failures that the caller should handle (not false negatives).
    """
    exe_path = paths.root() / "tools" / "bin" / "injector.exe"
    result = subprocess.run(
        [str(exe_path), "--verify", str(dll_path)],
        capture_output=True, timeout=60,
    )
    return result.returncode == 0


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
    except Exception as e:
        _log.error("Failed to launch Hearthstone.exe: %s", e)
        return None


# ── Single batch execution ────────────────────────────────────────────────────

def _check_missing_webps(entries, staging_dir, tracker):
    """Verify expected WebP files exist in staging/. Returns list of missing outNames."""
    missing = []
    for e in entries:
        expected = staging_dir / f"{e['outName']}.webp"
        if not expected.exists():
            tracker.error(f"Expected WebP missing: {e['outName']}.webp")
            missing.append(e["outName"])
    return missing


def run_one_batch(entries, batch_index, total_batches, game_root, staging_dir, tracker,
                  version_name=None, run_id=None):
    """Execute one batch: write JSON → launch game → collect WebP → detect crashes.

    Uses per-batch export dir export/batch_{N}_{random}/ to avoid cross-batch
    contamination. Returns (collected_count, rendering_outnames, unrendered_outnames).
    version_name/run_id address crash evidence under logs/card_image/v<version>/<run>/.
    """
    export_dir = game_root / "export" / f"batch_{batch_index + 1}_{secrets.token_hex(4)}"
    export_dir.mkdir(parents=True, exist_ok=True)
    json_path = game_root / "change_card.json"

    staging_dir.mkdir(parents=True, exist_ok=True)

    # Patch folder path in entries to point to this batch's export dir
    folder_rel = export_dir.relative_to(game_root).as_posix()
    for e in entries:
        e["folder"] = folder_rel
    entries[-1]["waitTime"] = 5

    try:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False)
    except OSError as e:
        tracker.fatal(
            f"Failed to write change_card.json: {e}",
            "card_image 失败",
            f"无法写入渲染指令文件: {e}",
        )

    tracker.info(f"Batch {batch_index + 1}/{total_batches}: {len(entries)} entries, launching game...")

    proc = _launch_game(game_root)
    if proc is None:
        if json_path.exists():
            json_path.unlink()
        shutil.rmtree(str(export_dir), ignore_errors=True)
        tracker.fatal(
            f"Batch {batch_index + 1}: game launch failed — Hearthstone.exe could not start",
            "card_image 失败",
            f"批次 {batch_index + 1} 启动失败，Hearthstone.exe 无法启动",
        )

    try:
        proc.wait(timeout=GAME_TIMEOUT)
        rc = proc.returncode
        tracker.info(f"Game exited, rc={rc}")
        crashed = (rc != 0)
    except subprocess.TimeoutExpired:
        _kill_process_tree(proc)
        tracker.fatal(
            f"Batch {batch_index + 1}: game timed out after {GAME_TIMEOUT}s — likely deadlock or memory issue",
            "card_image 失败",
            f"批次 {batch_index + 1} 超时 ({GAME_TIMEOUT}s)，疑似死循环或内存问题",
        )
    except Exception as e:
        tracker.error(f"Batch {batch_index + 1}: error waiting for game: {e}")
        _kill_process_tree(proc)
        crashed = True

    # Collect WebP files from export dir
    collected = 0
    if export_dir.exists():
        for webp in export_dir.glob("*.webp"):
            dest = staging_dir / webp.name
            try:
                shutil.move(str(webp), str(dest))
                collected += 1
            except OSError as e:
                tracker.error(f"Failed to move {webp.name}: {e}")

    tracker.info(f"Batch {batch_index + 1}: collected {collected} images")

    # Crash analysis
    rendering = []
    unrendered = []
    ck_dir = export_dir / "checkpoints"

    if crashed:
        if not ck_dir.exists():
            # startup_crash — checkpoints dir doesn't exist
            tracker.fatal(
                f"Batch {batch_index + 1}: startup_crash — game failed to start",
                "card_image 失败",
                f"批次 {batch_index + 1} startup_crash，游戏无法启动",
            )

        entry_by_outname = {e["outName"]: e["outName"] for e in entries}
        residual_files = [
            p.name for p in ck_dir.iterdir()
            if p.is_file() and not p.name.startswith(".")
        ]
        if residual_files:
            for fname in residual_files:
                if fname in entry_by_outname:
                    rendering.append(fname)
            # unrendered = entries not collected and not in rendering
            collected_names = {p.stem for p in staging_dir.glob("*.webp")
                               if any(e["outName"] == p.stem for e in entries)}
            for e in entries:
                if e["outName"] not in collected_names and e["outName"] not in rendering:
                    unrendered.append(e["outName"])
            tracker.info(
                f"Batch {batch_index + 1}: mid_batch_crash — "
                f"rendering={len(rendering)}, unrendered={len(unrendered)}"
            )
        else:
            # pre_checkpoint — checkpoints dir exists but empty
            collected_names = {p.stem for p in staging_dir.glob("*.webp")
                               if any(e["outName"] == p.stem for e in entries)}
            for e in entries:
                if e["outName"] not in collected_names:
                    unrendered.append(e["outName"])
            tracker.info(f"Batch {batch_index + 1}: pre_checkpoint_crash — unrendered={len(unrendered)}")
    else:
        # No crash — just check for missing files
        missing = _check_missing_webps(entries, staging_dir, tracker)

    if crashed or (not crashed and missing):
        _preserve_player_log(batch_index,
                             len(unrendered) if crashed else len(missing),
                             crashed, tracker,
                             version_name=version_name, run_id=run_id)

    # Cleanup
    if json_path.exists():
        json_path.unlink()
    shutil.rmtree(str(export_dir), ignore_errors=True)

    return collected, rendering, unrendered


def _preserve_player_log(batch_index, issue_count, crashed, tracker,
                         version_name=None, run_id=None):
    """Copy Player.log/-prev to logs/card_image/v<version>/<run>/ as immutable evidence.

    Evidence is addressed by version + run so it is never overwritten by a later
    run and can be cited from render_blacklist entries.
    """
    from datetime import datetime
    from src.infra.paths import paths
    version_dir = f"v{version_name}" if version_name else "v_unknown"
    run_dir = run_id or datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_dir = paths.root() / "logs" / "card_image" / version_dir / run_dir
    log_dir.mkdir(parents=True, exist_ok=True)

    tag = "crash" if crashed else f"missing{issue_count}"
    batch_label = f"batch_{batch_index + 1}" if batch_index >= 0 else "batch_retry"

    for src_log, src_label in [(PLAYER_LOG, ""), (PLAYER_PREV_LOG, "-prev")]:
        dest = log_dir / f"{batch_label}_{tag}{src_label}.log"
        try:
            if src_log.exists():
                shutil.copy2(str(src_log), str(dest))
                tracker.info(f"Player{src_label}.log preserved → "
                             f"logs/card_image/{version_dir}/{run_dir}/{dest.name}")
        except OSError as e:
            tracker.error(f"Failed to preserve Player{src_label}.log: {e}")


def load_checkpoint(ck_path, version_name, core_hash, scope):
    """Return checkpoint dict if metadata matches, empty dict otherwise."""
    try:
        with open(ck_path, "rb") as f:
            data = tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError, OSError):
        return {}

    if data.get("version_name") != version_name:
        return {}
    if data.get("core_hash") != core_hash:
        return {}
    if data.get("scope") != scope:
        return {}

    return data


def save_checkpoint(ck_path, version_name, core_hash, scope,
                     completed, missing, crash_retry):
    """Atomically write checkpoint — tmp + replace to survive blue screen.

    Full rewrite via tomli_w. completed: list[int], missing: list[str],
    crash_retry: list[dict] with 'rendering'/'unrendered' keys.
    """
    import tomli_w
    data = {
        "version_name": version_name,
        "core_hash": core_hash,
        "scope": scope,
        "completed": sorted(completed),
        "missing": sorted(missing),
        "crash_retry": crash_retry,
    }
    tmp = ck_path.with_suffix(".tmp")
    ck_path.parent.mkdir(parents=True, exist_ok=True)
    with open(tmp, "wb") as f:
        tomli_w.dump(data, f)
    os.replace(tmp, ck_path)


# ── Render loop ───────────────────────────────────────────────────────────────

RenderResult = namedtuple("RenderResult", ["collected", "missing", "rendering"])


def run_render_loop(batches, game_root, staging_dir, tracker,
                    checkpoint_path=None, version_name=None,
                    core_hash=None, scope=None, run_id=None):
    """Execute all batches + crash retry convergence. Returns RenderResult.

    Checkpoint holds: completed batch indices, missing outNames (no-resource),
    crash_retry entries (rendering/unrendered). Startup crash → fatal.
    Checkpoint written whenever collected > 0 (atomic os.replace).
    """
    if run_id is None:
        run_id = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    total_collected = 0

    # Resume support
    missing = []
    crash_retry = []
    completed = set()
    if checkpoint_path is not None and version_name and scope and core_hash:
        ck = load_checkpoint(checkpoint_path, version_name, core_hash, scope)
        completed = set(ck.get("completed", []))
        missing = list(ck.get("missing", []))
        crash_retry = list(ck.get("crash_retry", []))

    if completed:
        tracker.info(f"Resuming: {len(completed)}/{len(batches)} batches already completed")

    # Phase 1 — regular batches
    for i, batch in enumerate(batches):
        if i in completed:
            tracker.info(f"Batch {i + 1}/{len(batches)}: SKIP (already completed)")
            continue

        collected, rendering, unrendered = run_one_batch(
            batch, i, len(batches), game_root, staging_dir, tracker,
            version_name=version_name, run_id=run_id,
        )
        total_collected += collected

        # Determine missing (non-crash) vs crash
        if len(rendering) == 0 and len(unrendered) == 0:
            # No crash — just compute missing
            for e in batch:
                if not (staging_dir / f"{e['outName']}.webp").exists():
                    if e["outName"] not in missing:
                        missing.append(e["outName"])
        else:
            crash_retry.append({
                "rendering": rendering,
                "unrendered": unrendered,
            })

        # Checkpoint if any progress made
        if collected > 0 and checkpoint_path is not None:
            completed.add(i)
            save_checkpoint(checkpoint_path, version_name, core_hash, scope,
                             completed, missing, crash_retry)

        is_last = (i == len(batches) - 1)
        if not is_last:
            tracker.info(f"Waiting {BATCH_INTERVAL}s before next batch...")
            time.sleep(BATCH_INTERVAL)

    # Phase 2 — crash retry convergence
    while any(cr["unrendered"] for cr in crash_retry):
        # Collect all unrendered cards, clear them from crash_retry
        retry_outnames = []
        new_crash_retry = []
        for cr in crash_retry:
            if cr["unrendered"]:
                retry_outnames.extend(cr["unrendered"])
                # Keep rendering, drop unrendered
                new_crash_retry.append({
                    "rendering": cr["rendering"],
                    "unrendered": [],
                })
            else:
                new_crash_retry.append(cr)
        crash_retry = new_crash_retry

        # Build retry entries from original batch entries
        entry_by_outname = {}
        for batch in batches:
            for e in batch:
                entry_by_outname[e["outName"]] = e

        retry_entries = [entry_by_outname[n] for n in retry_outnames if n in entry_by_outname]
        if not retry_entries:
            break

        tracker.info(f"Crash retry: {len(retry_entries)} cards")
        collected, rendering, unrendered = run_one_batch(
            retry_entries, -1, -1, game_root, staging_dir, tracker,
            version_name=version_name, run_id=run_id,
        )
        total_collected += collected

        if rendering or unrendered:
            crash_retry.append({"rendering": rendering, "unrendered": unrendered})

        if checkpoint_path is not None:
            save_checkpoint(checkpoint_path, version_name, core_hash, scope,
                             completed, missing, crash_retry)

    # Phase 3 — summary
    _log_missing_summary(missing, tracker)

    has_issues = any(cr["rendering"] for cr in crash_retry) or missing
    if has_issues:
        tracker.info("Checkpoint preserved — issues require manual investigation"
                     f" (rendering={sum(1 for cr in crash_retry if cr['rendering'])}, missing={len(missing)})")
    elif checkpoint_path is not None and checkpoint_path.exists():
        try:
            checkpoint_path.unlink()
        except OSError:
            pass

    # Cleanup export/ directory
    export_base = game_root / "export"
    if export_base.exists():
        shutil.rmtree(str(export_base), ignore_errors=True)

    rendering_count = sum(len(cr["rendering"]) for cr in crash_retry)
    return RenderResult(total_collected, missing, rendering_count)


def _log_missing_summary(missing, tracker):
    """Log summary of permanently missing cards."""
    if not missing:
        return
    tracker.info(f"=== Missing cards summary: {len(missing)} ===")
    for outname in sorted(missing):
        tracker.error(f"  Missing: {outname}")
    tracker.info(f"=== End of missing summary ===")


# ── Blacklist I/O ─────────────────────────────────────────────────────────────

def load_blacklist(path):
    """Load render_blacklist.toml, return set of dbf_ids to exclude.

    Format:
        [[entries]]
        dbf_id = 67890
    """
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError, OSError):
        return set()

    dbf_ids = set()
    for e in data.get("entries", []):
        if "dbf_id" in e:
            dbf_ids.add(e["dbf_id"])
    return dbf_ids


def save_blacklist(path, dbf_ids):
    """Save dbf_ids to render_blacklist.toml."""
    import tomli_w

    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"entries": [{"dbf_id": d} for d in sorted(dbf_ids)]}
    with open(path, "wb") as f:
        tomli_w.dump(data, f)
