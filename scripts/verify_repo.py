"""仓库结构聚合校验：decisions 骨架 + docs 卫生 + notes 卫生 + lab 结构 + specs 覆盖率。

用法: python scripts/verify_repo.py [--root <项目根>]
退出码 0 = 通过，1 = 有违规。_import/ 与 game/、tools/（外部快照）豁免。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

TIMESTAMP_NAME_RE = re.compile(r"\d{8}(T\d+)?$|\d{8}T\d+")
DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
SCRIPT_SUFFIXES = {".py", ".sh", ".ps1", ".cmd", ".bat", ".exe"}


def check_docs_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    docs = root / "docs"
    for entry in docs.iterdir():
        if entry.is_file() and entry.name != "AGENTS.md":
            errors.append(f"docs/ 根下不允许散文件: {entry.name}（找子树归宿或进 _import/）")
    return errors


def check_notes_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    notes = root / "docs" / "notes"
    if not notes.is_dir():
        return errors
    for path in notes.rglob("*"):
        if not path.is_file() or path.name == "README.md":
            continue
        rel = path.relative_to(root)
        if path.suffix in SCRIPT_SUFFIXES:
            errors.append(f"{rel}: notes/ 禁止脚本——长期工具去 scripts/，一次性去 lab/")
        if path.name.startswith("_"):
            errors.append(f"{rel}: notes/ 禁止下划线前缀（过程产物混入结论区的标志）")
        if TIMESTAMP_NAME_RE.search(path.stem):
            errors.append(f"{rel}: notes/ 文件名禁含时间戳（变体堆叠的标志）")
    return errors


def check_lab_structure(root: Path) -> list[str]:
    errors: list[str] = []
    lab = root / "lab"
    if not lab.is_dir():
        return errors
    for entry in lab.iterdir():
        if entry.name in {"AGENTS.md", "archived"}:
            continue
        if not entry.is_dir():
            errors.append(f"lab/{entry.name}: lab 根下禁止散文件（建 YYYY-MM-DD-<topic>/ 目录）")
            continue
        if not DATE_PREFIX_RE.match(entry.name):
            errors.append(f"lab/{entry.name}: 实验目录必须带日期前缀 YYYY-MM-DD-<topic>")
        elif not (entry / "NOTES.md").is_file():
            errors.append(f"lab/{entry.name}: 缺少 NOTES.md（目的/假设/过程/结论/去留决定）")
    return errors


def check_specs_coverage(root: Path) -> tuple[list[str], int]:
    """src/pipeline/<step> 必须有 docs/specs/pipeline/<step>/spec.md（src 迁入前跳过）。"""
    errors: list[str] = []
    steps_dir = root / "src" / "pipeline"
    if not steps_dir.is_dir():
        return errors, 0
    checked = 0
    for entry in sorted(steps_dir.iterdir()):
        if not entry.is_dir() or entry.name.startswith("__"):
            continue
        checked += 1
        spec = root / "docs" / "specs" / "pipeline" / entry.name / "spec.md"
        if not spec.is_file():
            errors.append(f"specs 覆盖缺口: src/pipeline/{entry.name} 无对应 docs/specs/pipeline/{entry.name}/spec.md")
    return errors, checked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()
    root = args.root

    errors: list[str] = []

    # 1. decisions 骨架（子进程复用，保持单文件可独立运行）
    r = subprocess.run(
        [sys.executable, str(root / "scripts" / "verify_decisions.py"), "--root", str(root)],
        capture_output=True, text=True, encoding="utf-8",
    )
    print(r.stdout.strip())
    if r.returncode != 0:
        errors.append("decisions 校验未通过（详见上方 FAIL 行）")

    # 2. docs / notes / lab 卫生
    for e in check_docs_hygiene(root):
        errors.append(f"FAIL {e}")
    for e in check_notes_hygiene(root):
        errors.append(f"FAIL {e}")
    for e in check_lab_structure(root):
        errors.append(f"FAIL {e}")

    # 3. specs 覆盖率
    spec_errors, checked = check_specs_coverage(root)
    errors.extend(f"FAIL {e}" for e in spec_errors)
    if checked:
        print(f"specs 覆盖率: 检查了 {checked} 个管线 step")

    for e in errors:
        print(e)
    print(f"{'通过' if not errors else '失败'}: {len(errors)} 个违规")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
