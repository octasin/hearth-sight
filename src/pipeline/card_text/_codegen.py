import re
import shutil
import subprocess
from datetime import datetime

from src.infra.builder_type_registry import get_builder_type_names
from src.infra.enum_extractor import enum_extractor
from src.infra.paths import paths

_GIT_TIMEOUT = 30


def _build_type_table(root):
    """Build builder type reference table for codegen prompt.

    Returns formatted string or error tuple.
    """
    names = get_builder_type_names()
    if enum_extractor.is_error(names):
        return names

    # Parse factory for class names: {enum_name: class_name}
    factory_path = root / "artifacts" / "full_cs" / "CardTextBuilderFactory.cs"
    try:
        factory_src = factory_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        factory_src = ""
    class_map = {}
    for m in re.finditer(
        r"case\s+Assets\.Card\.CardTextBuilderType\.(\w+)\s*:.*?new\s+(\w+)\(\)",
        factory_src, re.DOTALL,
    ):
        class_map[m.group(1)] = m.group(2)

    lines = ["type_id | C# enum_name | C# class"]
    lines.append("-------|-------------|---------")
    for type_id in sorted(names):
        enum_name = names[type_id]
        cls = class_map.get(enum_name, "(unknown)")
        lines.append(f"{type_id} | {enum_name} | {cls}")
    return "\n".join(lines)


def step_codegen(tracker):
    """If builder .cs changed, attempt to auto-fix the Python renderer via ccb.
    Returns ccb stdout string (empty if ccb not found or failed)."""
    tracker.info("Attempting codegen via ccb...")

    ccb = shutil.which("ccb") or shutil.which("claude")
    if ccb is None:
        tracker.error("ccb/claude not found on PATH — renderer code may be outdated")
        return ""

    root = paths.root()
    cardtext_cs = root / "artifacts" / "card_text_cs"
    full_cs = root / "artifacts" / "full_cs"
    renderer = root / "src" / "pipeline" / "card_text" / "renderer"

    # Build builder type reference table and write to renderer/ for ccb to read
    type_table = _build_type_table(root)
    if enum_extractor.is_error(type_table):
        tracker.fatal(
            f"Failed to extract CardTextBuilderType enum: {enum_extractor.error_message(type_table)}",
            "codegen 失败",
            f"CardTextBuilderType 枚举提取失败: {enum_extractor.error_message(type_table)}",
        )
    (renderer / "BUILDER_TYPES.md").write_text(
        f"# CardTextBuilderType → C# class mapping (auto-generated)\n\n{type_table}\n",
        encoding="utf-8",
    )

    prompt = f"""\
C# builder code updated at {cardtext_cs} — run `git diff HEAD` (ignore `version`) to see changes.

Update Python renderer in {renderer}/

Read PROMPT.md for conventions, mappings, and lessons learned.
Read BUILDER_TYPES.md for current CardTextBuilderType enum → class mapping.

CRITICAL — Always follow EntityDef (static) path:
  BuildCardTextInHand(EntityDef entityDef) → static browser rendering
  BuildCardTextInHand(Entity entity) → runtime only, IGNORE
  BuildCardTextInHistory(Entity entity) → runtime only, IGNORE
EntityDef path delegates to base → build_default (common_pipeline(raw) only).

Card data: card_data = {{
    "CARD": {{"m_textInHand": {{locale: str}}, "m_noteMiniGuid": str, "m_cardTextBuilderType": int}},
    "tags": {{str(tag_id): int}}  # missing → 0
}}

After changes: `uv run python -m src.run.inspect --builder=N` to verify.
"""

    # Write prompt to file, stream ccb output to log for real-time tailing
    reports_dir = paths.root() / "artifacts" / "codegen_reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    transcript_path = reports_dir / f"ccb_transcript_{timestamp}.txt"

    with open(transcript_path, "w", encoding="utf-8") as f:
        f.write(f"=== PROMPT ===\n{prompt}\n\n=== STDOUT ===\n")

    tracker.info(f"ccb transcript: {transcript_path}")

    def _append(text):
        with open(transcript_path, "a", encoding="utf-8") as f:
            f.write(text)

    try:
        result = subprocess.run(
            [ccb, "--print", "--permission-mode", "bypassPermissions",
             "--max-budget-usd", "5",
             "--add-dir", str(full_cs),
             "--add-dir", str(renderer),
             "--add-dir", str(cardtext_cs)],
            cwd=str(root),
            input=prompt,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=600,
        )
    except subprocess.TimeoutExpired:
        tracker.error("ccb timed out after 600s")
        _append("\n\n=== TIMED OUT after 600s ===\n")
        return ""
    except Exception as e:
        tracker.error(f"ccb failed: {e}")
        _append(f"\n\n=== EXCEPTION ===\n{e}\n")
        return ""

    _append(result.stdout)
    _append(f"\n\n=== EXIT CODE ===\n{result.returncode}\n")

    if result.returncode != 0:
        tracker.error(f"ccb exited with code {result.returncode}")
    else:
        tracker.info("ccb completed — renderer updated")
    return result.stdout


# ── renderer git ────────────────────────────────────────────────────────────────

def renderer_git_init(tracker):
    """Initialize git repo in renderer/ on first run."""
    renderer = paths.root() / "src" / "pipeline" / "card_text" / "renderer"
    if (renderer / ".git").exists():
        return

    tracker.info("Initializing git in renderer/...")

    result = subprocess.run(
        ["git", "init"], cwd=str(renderer), capture_output=True, text=True,
        timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        tracker.fatal(
            f"git init failed: {result.stderr}", "Git 初始化失败",
            f"renderer/ git init 失败: {result.stderr}",
        )

    for key in ["user.name", "user.email"]:
        result = subprocess.run(
            ["git", "config", key],
            cwd=str(renderer), capture_output=True, text=True,
            timeout=_GIT_TIMEOUT,
        )
        if not result.stdout.strip():
            result = subprocess.run(
                ["git", "config", "--global", key],
                capture_output=True, text=True, timeout=_GIT_TIMEOUT,
            )
            if not result.stdout.strip():
                tracker.fatal(
                    f"git {key} not configured", "Git 身份未配置",
                    f"请先配置 git {key}",
                )

    (renderer / ".gitignore").write_text("__pycache__/\n*.pyc\n", encoding="utf-8")

    subprocess.run(["git", "add", "-A"], cwd=str(renderer), capture_output=True,
                   timeout=_GIT_TIMEOUT)
    result = subprocess.run(
        ["git", "commit", "-m", "initial baseline"],
        cwd=str(renderer), capture_output=True, text=True, timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        tracker.fatal(
            f"git commit failed: {result.stderr}", "Git 提交失败",
            f"renderer/ 首次提交失败: {result.stderr}",
        )
    tracker.info("Git repo initialized in renderer/")


def renderer_git_snapshot(version_name, tracker):
    """Commit current renderer/ state as pre-codegen baseline."""
    renderer = paths.root() / "src" / "pipeline" / "card_text" / "renderer"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    subprocess.run(["git", "add", "-A"], cwd=str(renderer), capture_output=True,
                   timeout=_GIT_TIMEOUT)
    result = subprocess.run(
        ["git", "commit", "-m", f"pre-codegen: {version_name} {timestamp}"],
        cwd=str(renderer), capture_output=True, text=True, timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        combined = result.stderr + result.stdout
        if "nothing to commit" not in combined:
            tracker.fatal(
                f"git commit failed: {result.stderr or result.stdout}", "Git 提交失败",
                f"renderer/ 快照提交失败: {result.stderr or result.stdout}",
            )


def renderer_git_diff(tracker):
    """Return (stat, full_diff) of uncommitted changes in renderer/."""
    renderer = paths.root() / "src" / "pipeline" / "card_text" / "renderer"

    stat = subprocess.run(
        ["git", "diff", "--stat", "HEAD"],
        cwd=str(renderer), capture_output=True, text=True, timeout=_GIT_TIMEOUT,
    )
    full = subprocess.run(
        ["git", "diff", "HEAD"],
        cwd=str(renderer), capture_output=True, text=True, timeout=_GIT_TIMEOUT,
    )
    return stat.stdout.strip(), full.stdout.strip()
