"""Codegen HTML 报告生成器。

生成自包含 HTML 文件，含 Tab 切换布局：
- 概览：版本信息 + 变更统计
- 源码变更：renderer/ git diff
- 渲染变更：逐卡 raw → before → after 对比
"""

import html as _html
import webbrowser
from datetime import datetime
from pathlib import Path

from src.infra.paths import paths


def generate_report(diff, source_stat, source_diff, version_name, core_hash, tracker):
    """生成自包含 HTML 报告，返回文件路径。

    diff: list of (dbf_id, locale, tb_type, raw_text, before_html, after_html)
    source_stat: git diff --stat 输出
    source_diff: git diff 完整输出
    """
    reports_dir = paths.root() / "artifacts" / "codegen_reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_path = reports_dir / f"codegen_{timestamp}.html"

    # ── 聚合数据 ──────────────────────────────────────────────────────────────

    n_source_files = _count_source_files(source_stat)
    n_cards = len({d[0] for d in diff})
    n_locales = len(diff)
    builder_types = sorted({d[2] for d in diff})

    # 按卡分组
    cards: dict[int, list[tuple[str, int, str, str, str]]] = {}
    for dbf_id, locale, tb_type, raw_text, before_html, after_html in diff:
        cards.setdefault(dbf_id, []).append((locale, tb_type, raw_text, before_html, after_html))

    # ── 生成 HTML ─────────────────────────────────────────────────────────────

    title = f"Codegen Report — {version_name} — {timestamp}"
    commit_msg = f"codegen: {version_name}"

    html_content = f"""\
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_html.escape(title)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, "Segoe UI", system-ui, sans-serif;
    background: #f5f5f5; color: #222; line-height: 1.5;
    max-width: 1200px; margin: 0 auto; padding: 20px;
  }}
  h1 {{ font-size: 1.3em; margin-bottom: 12px; }}
  h3 {{ font-size: 1em; margin: 16px 0 8px; }}

  /* 操作区 */
  .actions {{
    display: flex; gap: 16px; margin-bottom: 12px;
  }}
  .action {{
    flex: 1; background: #fff; border: 1px solid #ddd; border-radius: 6px;
    padding: 10px 14px;
  }}
  .action .label {{ font-size: 0.8em; color: #888; margin-bottom: 2px; }}
  .action .cmd {{
    font-family: "Cascadia Code", "Fira Code", Consolas, monospace;
    font-size: 0.85em; background: #f0f0f0; padding: 4px 8px;
    border-radius: 3px; word-break: break-all;
  }}
  .rollback .cmd {{ border-left: 3px solid #e74c3c; }}
  .commit .cmd {{ border-left: 3px solid #27ae60; }}

  /* 概览条 */
  .summary {{
    display: flex; gap: 24px; padding: 10px 14px;
    background: #fff; border: 1px solid #ddd; border-radius: 6px;
    margin-bottom: 12px; font-size: 0.9em; color: #555;
  }}
  .summary strong {{ color: #222; }}

  /* Tab 栏 */
  .tabs {{ display: flex; gap: 0; margin-bottom: 0; }}
  .tab {{
    padding: 8px 20px; border: 1px solid #ddd; border-bottom: none;
    background: #e8e8e8; cursor: pointer; font-size: 0.9em;
    border-radius: 6px 6px 0 0; margin-right: 2px;
  }}
  .tab.active {{ background: #fff; font-weight: 600; }}

  /* Tab 内容 */
  .tab-content {{ display: none; }}
  .tab-content.active {{ display: block; }}
  .tab-panel {{
    background: #fff; border: 1px solid #ddd; border-radius: 0 6px 6px 6px;
    padding: 20px; min-height: 200px;
  }}

  /* 概览 tab */
  .overview-table {{ width: 100%; border-collapse: collapse; }}
  .overview-table td {{ padding: 4px 12px 4px 0; }}
  .overview-table td:first-child {{ color: #888; white-space: nowrap; }}

  /* 源码 diff */
  .diff-stat {{ font-size: 0.85em; color: #666; margin-bottom: 8px; }}
  .diff-body {{
    font-family: "Cascadia Code", "Fira Code", Consolas, monospace;
    font-size: 0.8em; line-height: 1.4; overflow-x: auto;
    white-space: pre; background: #fafafa; padding: 14px;
    border: 1px solid #eee; border-radius: 4px;
  }}

  /* 渲染变更 */
  .card-group {{
    border: 1px solid #eee; border-radius: 6px; margin-bottom: 12px;
    overflow: hidden;
  }}
  .card-header {{
    background: #f8f8f8; padding: 8px 14px; font-weight: 600;
    font-size: 0.9em; border-bottom: 1px solid #eee;
  }}
  .card-table {{ width: 100%; border-collapse: collapse; font-size: 0.85em; }}
  .card-table th {{
    background: #fafafa; padding: 6px 10px; text-align: left;
    border-bottom: 1px solid #eee; color: #888; font-weight: 500;
    white-space: nowrap;
  }}
  .card-table td {{
    padding: 6px 10px; border-bottom: 1px solid #f0f0f0;
    vertical-align: top; word-break: break-word;
  }}
  .card-table .loc {{ font-weight: 500; white-space: nowrap; }}
  .card-table .before {{ color: #c0392b; }}
  .card-table .after {{ color: #27ae60; }}

  /* 空状态 */
  .empty {{ color: #999; font-style: italic; padding: 20px; }}
</style>
</head>
<body>

<h1>{_html.escape(title)}</h1>

<!-- 操作区 -->
<div class="actions">
  <div class="action rollback">
    <div class="label">回滚（撤销所有 codegen 改动）</div>
    <div class="cmd">cd src/pipeline/card_text/renderer &amp;&amp; git reset --hard HEAD</div>
  </div>
  <div class="action commit">
    <div class="label">提交（接受 codegen 改动）</div>
    <div class="cmd">cd src/pipeline/card_text/renderer &amp;&amp; git add -A &amp;&amp; git commit -m "{_html.escape(commit_msg)}"</div>
  </div>
</div>

<!-- 概览条 -->
<div class="summary">
  <span>源码变更：<strong>{n_source_files}</strong> 个文件</span>
  <span>渲染变更：<strong>{n_cards}</strong> 张卡，<strong>{n_locales}</strong> 个 locale</span>
</div>

<!-- Tab 栏 -->
<div class="tabs">
  <div class="tab active" onclick="switchTab('overview')">概览</div>
  <div class="tab" onclick="switchTab('source')">源码变更</div>
  <div class="tab" onclick="switchTab('render')">渲染变更</div>
</div>

<!-- Tab: 概览 -->
<div id="tab-overview" class="tab-content active">
  <div class="tab-panel">
    <table class="overview-table">
      <tr><td>版本</td><td>{_html.escape(version_name)}</td></tr>
      <tr><td>core_hash</td><td style="font-family:monospace;font-size:0.85em;">{_html.escape(core_hash)}</td></tr>
      <tr><td>源码变更</td><td>{n_source_files} 个文件</td></tr>
      <tr><td>渲染变更</td><td>{n_cards} 张卡，{n_locales} 个 locale</td></tr>
      <tr><td>受影响的 builder type</td><td>{", ".join(str(t) for t in builder_types) if builder_types else "—"}</td></tr>
    </table>
  </div>
</div>

<!-- Tab: 源码变更 -->
<div id="tab-source" class="tab-content">
  <div class="tab-panel">
{_render_source_tab(source_stat, source_diff)}
  </div>
</div>

<!-- Tab: 渲染变更 -->
<div id="tab-render" class="tab-content">
  <div class="tab-panel">
{_render_render_tab(cards)}
  </div>
</div>

<script>
function switchTab(name) {{
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  document.querySelector('.tab[onclick*="' + name + '"]').classList.add('active');
  document.getElementById('tab-' + name).classList.add('active');
}}
</script>

</body>
</html>
"""
    report_path.write_text(html_content, encoding="utf-8")
    tracker.info(f"Codegen report: {report_path}")
    webbrowser.open(str(report_path))
    return report_path


# ═══════════════════════════════════════════════════════════════════════════════
# 内部 helper
# ═══════════════════════════════════════════════════════════════════════════════

def _count_source_files(stat: str) -> int:
    """从 git diff --stat 输出中提取文件数。空字符串返回 0。"""
    if not stat.strip():
        return 0
    # stat 最后一行形如 " 3 files changed, 15 insertions(+), 2 deletions(-)"
    # 若无变动，git diff --stat 不输出最后一行汇总
    return len([l for l in stat.strip().split("\n") if l.strip()])


def _render_source_tab(stat: str, full: str) -> str:
    if not stat and not full:
        return '<div class="empty">No source changes detected.</div>'

    parts = []
    if stat:
        parts.append(f'<div class="diff-stat">{_html.escape(stat)}</div>')
    if full:
        parts.append(f'<div class="diff-body">{_html.escape(full)}</div>')
    else:
        parts.append('<div class="empty">No diff content.</div>')
    return "\n".join(parts)


def _render_render_tab(cards: dict[int, list]) -> str:
    if not cards:
        return '<div class="empty">No render changes detected.</div>'

    parts = []
    for dbf_id in sorted(cards):
        entries = cards[dbf_id]
        tb_type = entries[0][1]

        rows_html = ""
        for locale, _, raw_text, before_html, after_html in entries:
            rows_html += (
                "<tr>"
                f'<td class="loc">{_html.escape(locale)}</td>'
                f"<td>{_html.escape(raw_text)}</td>"
                f'<td class="before">{_html.escape(before_html)}</td>'
                f'<td class="after">{_html.escape(after_html)}</td>'
                "</tr>\n"
            )

        parts.append(f"""\
<div class="card-group">
  <div class="card-header">Card {dbf_id} (type={tb_type})</div>
  <table class="card-table">
    <tr><th>Locale</th><th>Raw Text</th><th>Before</th><th>After</th></tr>
    {rows_html}</table>
</div>""")

    return "\n".join(parts)
