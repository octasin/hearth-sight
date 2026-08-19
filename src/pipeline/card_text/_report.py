"""Codegen HTML 报告生成器 — 使用 jinja2 模板。

生成自包含 HTML 文件，含 Tab 切换布局：
- 概览：版本信息 + 变更统计
- C# 变更：card_text_cs side-by-side diff（触发 codegen 的游戏代码变更）
- Python 变更：renderer/ side-by-side diff（codegen 对渲染器的改动）
- 渲染变更：逐卡 raw → before → after 对比
"""

import difflib
import html
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup

from src.infra.paths import paths

_GIT_TIMEOUT = 10

_template_dir = Path(__file__).parent
_env = Environment(loader=FileSystemLoader(str(_template_dir)), autoescape=True)


def side_by_side_diff(repo_path: Path) -> list[dict]:
    """Generate side-by-side HTML for all uncommitted changes in a git repo.
    Returns list of {filename, html, is_new} dicts (empty if no changes).
    """
    if not (repo_path / ".git").exists():
        return []

    # Modified tracked files
    result = subprocess.run(
        ["git", "diff", "--name-only", "HEAD"],
        cwd=str(repo_path), capture_output=True, text=True, timeout=_GIT_TIMEOUT,
    )
    modified = [f for f in result.stdout.strip().split("\n") if f and f != "version"]

    # New untracked files
    result = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=str(repo_path), capture_output=True, text=True, timeout=_GIT_TIMEOUT,
    )
    new_files = [f for f in result.stdout.strip().split("\n") if f]

    if not modified and not new_files:
        return []

    d = difflib.HtmlDiff(tabsize=4, wrapcolumn=100)
    files = []

    for filename in modified:
        before = _git_show(repo_path, filename)
        before_lines = before.splitlines(keepends=True) if before else [""]
        filepath = repo_path / filename
        try:
            after_text = filepath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        after_lines = after_text.splitlines(keepends=True)

        table = d.make_table(
            before_lines, after_lines,
            fromdesc=f"{filename} (修改前)",
            todesc=f"{filename} (修改后)",
            context=True, numlines=3,
        )
        table = table.replace(" nowrap=\"nowrap\"", "").replace("&nbsp;", " ")

        # Build highlighted full-file views (before=red deletions, after=green additions)
        opcodes = difflib.SequenceMatcher(None, before_lines, after_lines).get_opcodes()
        before_full = _highlight_lines(before_lines, opcodes, side="before")
        after_full = _highlight_lines(after_lines, opcodes, side="after")

        files.append({
            "filename": filename,
            "diff_html": Markup(f"<div class=\"diff-wrapper\">{table}</div>"),
            "before_html": Markup(f"<pre class=\"full-file\">{before_full}</pre>"),
            "after_html": Markup(f"<pre class=\"full-file\">{after_full}</pre>"),
            "is_new": False,
        })

    for filename in new_files:
        filepath = repo_path / filename
        try:
            content = filepath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if len(content) > 50000:
            content = content[:50000] + "\n... (truncated)"
        files.append({
            "filename": filename,
            "diff_html": Markup(f"<pre class=\"new-file\">{html.escape(content)}</pre>"),
            "is_new": True,
        })

    return files


def _git_show(repo_path: Path, filename: str) -> str:
    """Get file content at HEAD from git repo."""
    result = subprocess.run(
        ["git", "show", f"HEAD:{filename}"],
        cwd=str(repo_path), capture_output=True, text=True, timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        return ""
    return result.stdout


def _highlight_lines(lines, opcodes, side):
    """Build HTML for a file with changed lines highlighted.
    side='before': deleted/replaced lines in red (diff_sub)
    side='after':  inserted/replaced lines in green (diff_add)
    """
    parts = []
    cls_map = {"delete": "diff_sub", "replace": "diff_chg", "insert": "diff_add"}
    for tag, i1, i2, j1, j2 in opcodes:
        if side == "before":
            if tag in ("delete", "replace"):
                for line in lines[i1:i2]:
                    parts.append(f'<span class="{cls_map[tag]}">{html.escape(line)}</span>')
            elif tag == "equal":
                for line in lines[i1:i2]:
                    parts.append(html.escape(line))
        else:  # after
            if tag in ("insert", "replace"):
                for line in lines[j1:j2]:
                    parts.append(f'<span class="{cls_map[tag]}">{html.escape(line)}</span>')
            elif tag == "equal":
                for line in lines[j1:j2]:
                    parts.append(html.escape(line))
    return "".join(parts)


def generate_report(diff, cs_repo, py_repo, ccb_output,
                    version_name, core_hash, tracker):
    """生成自包含 HTML 报告，返回文件路径。

    diff: list of (dbf_id, locale, tb_type, raw_text, before_html, after_html)
    cs_repo:  card_text_cs git repo path
    py_repo:  renderer git repo path
    ccb_output: ccb stdout（codegen AI 的工作输出）
    """
    reports_dir = paths.root() / "artifacts" / "codegen_reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_path = reports_dir / f"codegen_{timestamp}.html"

    cs_files = side_by_side_diff(Path(cs_repo))
    py_files = side_by_side_diff(Path(py_repo))
    n_cs_files = len(cs_files)
    n_py_files = len(py_files)

    n_cards = len({d[0] for d in diff})
    n_locales = len(diff)
    builder_types = sorted({d[2] for d in diff})

    cards_data: list[dict] = []
    card_groups: dict[int, list[tuple[str, int, str, str, str]]] = {}
    for dbf_id, locale, tb_type, raw_text, before_html, after_html in diff:
        card_groups.setdefault(dbf_id, []).append(
            (locale, tb_type, raw_text, before_html, after_html))

    for dbf_id in sorted(card_groups):
        entries = card_groups[dbf_id]
        cards_data.append({
            "dbf_id": dbf_id,
            "tb_type": entries[0][1],
            "entries": [
                {"locale": loc, "raw_text": raw, "before_html": before, "after_html": after}
                for loc, _, raw, before, after in entries
            ],
        })

    template = _env.get_template("_report_template.html")
    html_content = template.render(
        title=f"Codegen Report — {version_name} — {timestamp}",
        version_name=version_name,
        core_hash=core_hash,
        n_cs_files=n_cs_files,
        n_py_files=n_py_files,
        n_cards=n_cards,
        n_locales=n_locales,
        builder_types_str=", ".join(str(t) for t in builder_types) if builder_types else "—",
        cs_files=cs_files,
        py_files=py_files,
        ccb_output=ccb_output or "",
        cards=cards_data,
    )

    report_path.write_text(html_content, encoding="utf-8")
    tracker.info(f"Codegen report: {report_path}")
    webbrowser.open(str(report_path))
    return report_path
