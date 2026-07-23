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
    """If builder .cs changed, attempt to auto-fix the Python renderer via ccb."""
    tracker.info("Attempting codegen via ccb...")

    ccb = shutil.which("ccb") or shutil.which("claude")
    if ccb is None:
        tracker.error("ccb/claude not found on PATH — renderer code may be outdated")
        return

    root = paths.root()
    cardtext_cs = root / "artifacts" / "card_text_cs"
    full_cs = root / "artifacts" / "full_cs"
    renderer = root / "src" / "pipeline" / "card_text" / "renderer"
    infra = root / "src" / "infra"

    # Build builder type reference table
    type_table = _build_type_table(root)
    if enum_extractor.is_error(type_table):
        tracker.fatal(
            f"Failed to extract CardTextBuilderType enum: {enum_extractor.error_message(type_table)}",
            "codegen 失败",
            f"CardTextBuilderType 枚举提取失败: {enum_extractor.error_message(type_table)}",
        )

    lessons_ref = ""
    prompt_md = renderer / "PROMPT.md"
    if prompt_md.exists():
        lessons_ref = f"\nAlso read {prompt_md} for lessons learned from past codegen runs."

    prompt = f"""\
The C# card_text_renderer code has been updated. The git repo at:
  {cardtext_cs}
contains the new .cs files as uncommitted changes. Run `git diff HEAD` (ignoring
the `version` file) to see what C# builder code changed since the last baseline.

Update the Python implementation in:
  {renderer}

CRITICAL — Always follow the EntityDef (static) path:
  BuildCardTextInHand(EntityDef entityDef) → static rendering for card browser
  BuildCardTextInHand(Entity entity)       → runtime only, IGNORE
  BuildCardTextInHistory(Entity entity)    → runtime only, IGNORE
If the EntityDef path delegates to base.BuildCardTextInHand(entityDef), that
maps to build_default in Python (= common_pipeline(raw) only).

Card data structure (what each builder receives):
  card_data = {{
      "CARD": {{
          "m_textInHand":        {{{{locale: str}}}},  # raw template, may be ""
          "m_noteMiniGuid":      str,              # cardID e.g. "LOOT_051"
          "m_cardTextBuilderType": int,
      }},
      "tags":                   {{{{str(tag_id): int}}}},  # missing tag → 0
  }}

C# → Python mapping:
  entityDef.GetTag(GAME_TAG.XXX)        → _get_tag(tags, tag_id_int)  # default 0
  entityDef.GetCardId()                 → card_data["CARD"]["m_noteMiniGuid"]
  TextUtils.TransformCardText(...)      → common_pipeline(text)
  GameStrings.Get("GAMEPLAY_XXX")       → strings.load(locale, "GAMEPLAY").get(key)
                                           (use strings.is_error() guard, fallback enUS)
  GameStrings.Get("GLOBAL_XXX")         → strings.load(locale, "GLOBAL").get(key)
  GameStrings.Format("XXX", n)          → get_gs(locale, "XXX", default).format(n)
  Entity name refs requiring runtime    → _unknown_placeholder(locale)

File mapping — what to modify:
  builders.py          → add/modify builder functions, update BUILDERS dict
  game_strings.py      → only if a new hardcoded string exception is needed
  common.py            → only if C# base pipeline (TransformCardTextImpl) changed
  bonus_effects.py     → do NOT modify (singular forms, hardcoded)
  minion_type_ref.py   → do NOT modify (hardcoded, prevents game deletion)
  __init__.py          → do NOT modify

What to look for in `git diff HEAD`:
  1. New `case TYPE: return new Xxx()` in factory → new builder type
  2. Changed `case TYPE:` block in factory (e.g. SetTagRefType, constructor args,
     different GAME_TAG reference) → existing builder behavior changed.
     Read the corresponding builder .cs file, trace the EntityDef path,
     update the Python builder.
  3. Any GAME_TAG change (TAG_SCRIPT_DATA_NUM_6 → TAG_SCRIPT_DATA_NUM_5) anywhere
     in the diff → update the corresponding tag ID in the Python builder.
  4. Changed method bodies in builder .cs files → same as #2.
  5. Changed base class (CardTextBuilder.cs) → may affect common.py.

  For #2 and #3: the diff shows WHAT changed but not WHY. Read the full .cs file
  for the affected builder to understand the new behavior before porting it.

Builder type mapping (extracted from Assembly-CSharp.dll):
{type_table}

  - Name new builders `build_snake_case` from C# PascalCase class name
  - Add docstring: builder type name and enum value

Important:
  - raw text (m_textInHand) can differ per locale. Handle @ and {{{{N}}}} patterns
    generically, based on the C# logic, not a single locale's template.
  - Use `tags.get(str(tag_id), 0)` — most missing tags default to 0
  - After changes: run `uv run python -m src.run.inspect --builder=N` for the
    affected type to verify the rendered text matches expectations
  - If a builder type is removed from C#, leave the Python builder in place
    with a comment — do not delete
  - Use infra modules, never access game files directly
  - Don't add new dependencies
{lessons_ref}
"""
    try:
        result = subprocess.run(
            [ccb, "-p", prompt,
             "--add-dir", str(full_cs),
             "--add-dir", str(renderer),
             "--add-dir", str(cardtext_cs)],
            cwd=str(root),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=600,
        )
        if result.returncode != 0:
            tracker.error(f"ccb exited with code {result.returncode}: {result.stderr[:500]}")
        else:
            tracker.info("ccb completed — renderer updated")
    except subprocess.TimeoutExpired:
        tracker.error("ccb timed out after 600s")
    except Exception as e:
        tracker.error(f"ccb failed: {e}")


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
    if result.returncode != 0 and "nothing to commit" not in result.stderr:
        tracker.fatal(
            f"git commit failed: {result.stderr}", "Git 提交失败",
            f"renderer/ 快照提交失败: {result.stderr}",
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
