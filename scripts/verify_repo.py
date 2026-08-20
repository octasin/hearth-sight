"""仓库结构聚合校验：decisions 骨架 + docs 卫生 + notes 卫生 + lab 结构 + specs 覆盖率。

用法: python scripts/verify_repo.py [--root <项目根>]
退出码 0 = 通过，1 = 有违规。_import/ 与 game/、tools/（外部快照）豁免。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import re
import subprocess
import sys
from pathlib import Path

TIMESTAMP_NAME_RE = re.compile(r"\d{8}(T\d+)?$|\d{8}T\d+")
DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
SCRIPT_SUFFIXES = {".py", ".sh", ".ps1", ".cmd", ".bat", ".exe"}

# 入口文件行数预算（pika 有界加载的机制化）：入口是地图不是堆场，超标内容下沉 specs/decisions
LINE_BUDGETS = {
    "AGENTS.md": 100,
    "docs/AGENTS.md": 150,
    "lab/AGENTS.md": 120,
}


def check_context_budgets(root: Path) -> list[str]:
    errors: list[str] = []
    for rel, budget in LINE_BUDGETS.items():
        path = root / rel
        if not path.is_file():
            continue
        n = len(path.read_text(encoding="utf-8").splitlines())
        if n > budget:
            errors.append(f"{rel}: {n} 行超出预算 {budget}——内容下沉到 specs/decisions，入口只留地图")
    return errors


# todo/ 卡片工作区机制：一卡一文件、骨架、6 周保鲜、数量预算、生成视图一致、活卡引用可解析
TODO_MAX_AGE_DAYS = 42
TODO_MAX_CARDS = 15
TODO_FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-[a-z0-9-]+\.md$")
TODO_TYPE_RE = re.compile(r"^type:\s*(task|question)\s*$", re.MULTILINE)
# 活卡引用可解析：正文点名的仓内路径必须存在。锚定已知根目录防散文误报；
# 前瞻排除紧随路径字符的匹配，防 hearth-sight/src/ 这类长路径的子串误报。
# 档案区（artifacts/backups）不锚定——历史证据引用允许死；URL 不在仓内不查。
TODO_REF_RE = re.compile(
    r"(?<![A-Za-z0-9_./\\-])((?:todo|docs|sql|scripts|src|tests|tools|config|run|lab)/[A-Za-z0-9_./~-]+)"
)


def check_todo_cards(root: Path) -> list[str]:
    import datetime as _dt

    errors: list[str] = []
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return errors
    today = _dt.date.today()
    cards: list[Path] = []
    for path in sorted(todo_dir.glob("*.md")):
        if path.name == "README.md":
            continue
        rel = f"todo/{path.name}"
        m = TODO_FILE_RE.match(path.name)
        if not m:
            errors.append(f"{rel}: 卡片文件名必须是 YYYY-MM-DD-<slug>.md")
            continue
        cards.append(path)
        text = path.read_text(encoding="utf-8")
        tm = TODO_TYPE_RE.search(text)
        if not tm:
            errors.append(f"{rel}: 缺 front-matter `type: task|question`")
            continue
        if tm.group(1) == "task" and not re.search(r"^## 判据\s*$", text, re.MULTILINE):
            errors.append(f"{rel}: task 卡片缺 `## 判据`——说不清判据的不是任务，去 lab 开实验")
        if tm.group(1) == "question":
            for sec in ("## 卡点", "## 解锁条件"):
                if not re.search(rf"^{sec}\s*$", text, re.MULTILINE):
                    errors.append(
                        f"{rel}: question 卡片缺 `{sec}`"
                        + ("——pika gate 的 release condition，写不出解锁条件先去 lab 开实验" if "解锁" in sec else "")
                    )
        created = _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        age = (today - created).days
        if age > TODO_MAX_AGE_DAYS:
            errors.append(f"{rel}: 卡片已 {age} 天（上限 {TODO_MAX_AGE_DAYS}）——删除 / 续命 / 转 lab 实验")
    if len(cards) > TODO_MAX_CARDS:
        errors.append(f"todo/: 活跃卡片 {len(cards)} 张超出预算 {TODO_MAX_CARDS}——裁决优先级")
    return errors


def check_todo_card_refs(root: Path) -> list[str]:
    """活卡引用可解析：卡片正文点名的仓内路径必须存在。

    断链病灶族（2026-08-20 三起成模式）：创建即断链 ×2 + 完成即删断链 ×1——
    卡片生命周期动作（建/删）从不连带引用方。本检查把"删卡+清理引用方"压进
    同一提交：删被引用卡的提交会因引用卡死链当场失败。只查 todo 活卡——
    decisions/notes 引用已删卡片是合法历史陈述（活文档链接必须活，档案允许死）。
    """
    errors: list[str] = []
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return errors
    for path in sorted(todo_dir.glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        for ref in sorted({m.group(1) for m in TODO_REF_RE.finditer(text)}):
            ref = ref.rstrip(".,")
            if ref and not (root / ref).exists():
                errors.append(
                    f"todo/{path.name}: 死链 {ref}——活卡引用必须可解析"
                    f"（删卡须同一提交清理引用方；历史引用写提交号，不写已删路径）"
                )
    return errors


def check_logs_hygiene(root: Path) -> list[str]:
    """logs/ 根下只允许子目录——散文件是过程产物漂移的标志（证据在版本目录内）。"""
    errors: list[str] = []
    logs = root / "logs"
    if not logs.is_dir():
        return errors
    for entry in logs.iterdir():
        if entry.is_file():
            errors.append(f"logs/{entry.name}: logs 根下禁止散文件——过程日志进 pipeline/<run>/，证据进 card_image/v<版本>/")
    return errors


def check_todo_index(root: Path) -> list[str]:
    """TODO.md 必须是 todo/ 卡片的生成视图：改卡片不重新生成即失败。"""
    sys.path.insert(0, str(root / "scripts"))
    try:
        import gen_todo
    except ImportError:
        return ["无法导入 scripts/gen_todo.py 做视图一致性检查"]
    finally:
        sys.path.pop(0)
    todo_md = root / "TODO.md"
    if not todo_md.is_file():
        return ["TODO.md 不存在——运行 python scripts/gen_todo.py"]
    current = todo_md.read_text(encoding="utf-8")
    if current != gen_todo.build_index(root):
        return ["TODO.md 与 todo/ 卡片不一致——运行 python scripts/gen_todo.py 重新生成（勿手改）"]
    return []


def check_docs_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    docs = root / "docs"
    for entry in docs.iterdir():
        if entry.is_file() and entry.name not in ("AGENTS.md", "glossary.md"):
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
        else:
            notes = entry / "NOTES.md"
            if not notes.is_file():
                errors.append(f"lab/{entry.name}: 缺少 NOTES.md（目的/假设/过程/结论/去留决定）")
            else:
                text = notes.read_text(encoding="utf-8")
                if not re.search(r"^## 目的\s*$", text, re.MULTILINE):
                    errors.append(f"lab/{entry.name}/NOTES.md: 缺少 `## 目的` 节")
                # pika 验证者独立性的结构化：实验关闭（写了去留）必须同时给出验证证据
                if re.search(r"^## 去留\s*$", text, re.MULTILINE) and not re.search(
                    r"^## 验证\s*$", text, re.MULTILINE
                ):
                    errors.append(
                        f"lab/{entry.name}/NOTES.md: 已有 `## 去留` 但缺 `## 验证`——"
                        f"promote/archive 必须附验证证据（测试/diff/报告），不写即视为未验证"
                    )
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


def check_spec_freshness(root: Path) -> list[str]:
    """spec↔code 新鲜度**报告**（非门禁，W3 ⑧）：代码侧最后提交晚于 spec 侧即列出。

    代码侧 = src/pipeline/<step>/ + 同名辅助包 src/<step>/（如 card_image 的
    render.py/regen.py）；spec 侧 = docs/specs/pipeline/<step>/ 整目录。
    按最后提交时间比较——pika 承诺哈希思想的 git 落地，与覆盖率检查互补。
    未提交的工作区变更不在 git 历史里，本报告只看已提交部分。
    """
    steps_dir = root / "src" / "pipeline"
    if not steps_dir.is_dir():
        return []

    def last_commit(*paths: Path) -> str:
        rel = [str(p.relative_to(root)) for p in paths]
        r = subprocess.run(
            # --no-merges：absorb 类合并提交不是语义变更——P2.2 比 specs 吸收晚 22 秒，
            # 不排除则全部 step 永久误报（2026-08-20 首跑实测 17 条全为该伪信号）
            ["git", "log", "-1", "--no-merges", "--format=%cI", "--", *rel],
            cwd=root, capture_output=True, text=True, encoding="utf-8",
        )
        return r.stdout.strip()

    stale = []
    for entry in sorted(steps_dir.iterdir()):
        if not entry.is_dir() or entry.name.startswith("__"):
            continue
        spec_dir = root / "docs" / "specs" / "pipeline" / entry.name
        if not (spec_dir / "spec.md").is_file():
            continue  # 无 spec 的缺口由覆盖率门禁管
        code_paths = [entry]
        sibling = root / "src" / entry.name
        if sibling.is_dir():
            code_paths.append(sibling)
        code_ts = last_commit(*code_paths)
        spec_ts = last_commit(spec_dir)
        if not code_ts or not spec_ts:
            continue  # 一侧尚无提交历史（新迁入），不作判断
        if code_ts > spec_ts:
            stale.append(f"{entry.name}: code {code_ts[:10]} > spec {spec_ts[:10]}")
    return stale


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

    # 2. docs / notes / lab 卫生 + 入口行数预算
    for e in check_docs_hygiene(root):
        errors.append(f"FAIL {e}")
    for e in check_notes_hygiene(root):
        errors.append(f"FAIL {e}")
    for e in check_lab_structure(root):
        errors.append(f"FAIL {e}")
    for e in check_context_budgets(root):
        errors.append(f"FAIL {e}")
    for e in check_todo_cards(root):
        errors.append(f"FAIL {e}")
    for e in check_todo_card_refs(root):
        errors.append(f"FAIL {e}")
    for e in check_todo_index(root):
        errors.append(f"FAIL {e}")
    for e in check_logs_hygiene(root):
        errors.append(f"FAIL {e}")

    # 3. specs 覆盖率 + 新鲜度报告
    spec_errors, checked = check_specs_coverage(root)
    errors.extend(f"FAIL {e}" for e in spec_errors)
    if checked:
        print(f"specs 覆盖率: 检查了 {checked} 个管线 step")
    stale = check_spec_freshness(root)
    if stale:
        print(f"specs 新鲜度: {len(stale)} 个 step 的 spec 落后于代码（报告，非门禁）:")
        for s in stale:
            print(f"    {s}")
    elif checked:
        print("specs 新鲜度: 全部与代码同步（按最后提交比较）")

    for e in errors:
        print(e)
    print(f"{'通过' if not errors else '失败'}: {len(errors)} 个违规")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
