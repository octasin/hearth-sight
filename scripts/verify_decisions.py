"""校验 docs/decisions/ 的路径编码与文件骨架。

用法: python scripts/verify_decisions.py [--root <项目根>]
默认根为脚本所在目录的上一级。退出码 0 = 通过，1 = 有违规。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LIFECYCLES = {"implemented", "rejected", "archived"}
CLASSES = {"bug-fix", "architecture", "process", "feature"}

REQUIRED_SECTIONS = {
    "implemented": ["## Problem", "## Decision", "## Alternatives considered", "## Consequences"],
    "rejected": ["## Problem", "## Alternatives considered"],
    "archived": ["## Problem", "## Decision", "## Alternatives considered", "## Consequences"],
}
BUGFIX_EQUIV = {"## Decision": ["## Root cause", "## Fix"]}

FILENAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md$")
STATUS_RE = re.compile(r"^Status: (.+)$", re.MULTILINE)
TITLE_RE = re.compile(r"^# Decision: .+$", re.MULTILINE)
ARCHIVED_LINE_RE = re.compile(r"^Archived: \d{4}-\d{2}-\d{2}$", re.MULTILINE)
PLACEHOLDER = "<!-- alternatives-not-recorded"


def check_file(path: Path, lifecycle: str) -> list[str]:
    errors: list[str] = []
    rel = str(path)
    text = path.read_text(encoding="utf-8")

    if not TITLE_RE.search(text):
        errors.append(f"{rel}: 第一行标题必须是 `# Decision: <标题>`")
    m = STATUS_RE.search(text)
    if not m:
        errors.append(f"{rel}: 缺少 `Status:` 行")
    else:
        status = m.group(1).strip()
        if lifecycle in {"implemented", "archived"} and status != "implemented":
            errors.append(f"{rel}: {lifecycle}/ 下 Status 必须是 `implemented`，实际 `{status}`")
        if lifecycle == "rejected" and not status.startswith("rejected — "):
            errors.append(f"{rel}: rejected/ 下 Status 必须是 `Status: rejected — <一行理由>`，实际 `{status}`")

    if lifecycle == "archived" and not ARCHIVED_LINE_RE.search(text):
        errors.append(f"{rel}: archived/ 必须在 Status 行下方有 `Archived: YYYY-MM-DD`")

    required = list(REQUIRED_SECTIONS[lifecycle])
    if path.parent.name == "bug-fix":
        for i, sec in enumerate(required):
            if sec in BUGFIX_EQUIV:
                required[i : i + 1] = BUGFIX_EQUIV[sec]
    for sec in required:
        if not re.search(rf"^{re.escape(sec)}\s*$", text, re.MULTILINE):
            errors.append(f"{rel}: 缺少必需章节 `{sec}`")

    if lifecycle in {"implemented", "archived"}:
        for banned in ["## Proposal", "## Plan", "## Acceptance criteria"]:
            if re.search(rf"^{re.escape(banned)}\s*$", text, re.MULTILINE):
                errors.append(f"{rel}: 已落地记录不允许提案体章节 `{banned}`（用 Decision/Consequences 表达）")

    m = re.search(r"^## Alternatives considered\s*$", text, re.MULTILINE)
    if m:
        rest = text[m.end():]
        body = rest.split("\n## ", 1)[0].strip()
        if not body and PLACEHOLDER not in rest.split("\n## ", 1)[0]:
            errors.append(f"{rel}: `## Alternatives considered` 为空——每个被否方案一段，或写占位注释")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    base = args.root / "docs" / "decisions"
    if not base.is_dir():
        print(f"错误: {base} 不存在", file=sys.stderr)
        return 1

    errors: list[str] = []
    seen_files = 0
    for path in sorted(base.rglob("*.md")):
        if path.name == "README.md":
            continue
        rel_from_base = path.relative_to(base)
        parts = rel_from_base.parts
        if len(parts) != 3 or parts[0] not in LIFECYCLES or parts[1] not in CLASSES:
            errors.append(f"{path}: 路径必须是 {{lifecycle}}/{{class}}/YYYY-MM-DD-主题.md，实际 {rel_from_base}")
            continue
        if not FILENAME_RE.match(parts[2]):
            errors.append(f"{path}: 文件名必须是 YYYY-MM-DD-小写连字符主题.md")
            continue
        seen_files += 1
        errors.extend(check_file(path, parts[0]))

    for e in errors:
        print(f"FAIL {e}")
    print(f"{'通过' if not errors else '失败'}: 检查了 {seen_files} 条决策记录, {len(errors)} 个违规")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
