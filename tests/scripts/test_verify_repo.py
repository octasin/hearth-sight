"""verify_repo——引用完整性门禁。

意图源: scripts/verify_repo.py 模块自述（活卡引用可解析 + 活文档引用可
解析 + 过时嫌疑报告——断链病灶族门禁；区域地图锚定目录白名单）。legacy
覆盖好（CJK 前缀/尾点/子串/归档区豁免/notes-decisions 豁免/运行期产物
豁免/无 git 优雅跳过）原样保留。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.verify_repo import check_live_doc_refs, check_todo_card_refs, report_doc_code_staleness


def _card(root: Path, name: str, text: str) -> None:
    d = root / "todo"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


def test_dangling_ref_flagged(tmp_path):
    _card(tmp_path, "2026-08-20-a.md", "细节见 todo/2026-08-20-gone.md。\n")
    errs = check_todo_card_refs(tmp_path)
    assert any("todo/2026-08-20-gone.md" in e for e in errs)


def test_live_ref_passes(tmp_path):
    notes = tmp_path / "docs" / "notes"
    notes.mkdir(parents=True)
    (notes / "a.md").write_text("x", encoding="utf-8")
    _card(tmp_path, "2026-08-20-a.md", "见 docs/notes/a.md。\n")
    assert check_todo_card_refs(tmp_path) == []


def test_cjk_prefix_still_matches(tmp_path):
    # 中文紧跟路径（中文写作无空格）也必须能抓到
    _card(tmp_path, "2026-08-20-a.md", "细节在docs/notes/gone.md里。\n")
    assert any("docs/notes/gone.md" in e for e in check_todo_card_refs(tmp_path))


def test_trailing_period_stripped(tmp_path):
    notes = tmp_path / "docs" / "notes"
    notes.mkdir(parents=True)
    (notes / "a.md").write_text("x", encoding="utf-8")
    _card(tmp_path, "2026-08-20-a.md", "see docs/notes/a.md.\n")
    assert check_todo_card_refs(tmp_path) == []


def test_embedded_substring_not_matched(tmp_path):
    # 更长路径的子串（前缀是 / - 等路径字符）不算本仓引用
    _card(tmp_path, "2026-08-20-a.md", r"参照 D:\code\hearth-sight/src/gone.py。")
    assert check_todo_card_refs(tmp_path) == []


def test_archive_zone_refs_unchecked(tmp_path):
    # artifacts/backups 不在锚定目录——历史证据引用允许死
    _card(tmp_path, "2026-08-20-a.md", "证据在 artifacts/v320/gone.md。\n")
    assert check_todo_card_refs(tmp_path) == []


def test_readme_not_checked(tmp_path):
    _card(tmp_path, "README.md", "示例：todo/2099-01-01-x.md\n")
    assert check_todo_card_refs(tmp_path) == []


# ---- check_live_doc_refs：活表面白名单 + notes/decisions 豁免 ----


def test_live_surface_dangling_flagged(tmp_path):
    (tmp_path / "AGENTS.md").write_text("入口见 src/pipeline/gone/\n", encoding="utf-8")
    errs = check_live_doc_refs(tmp_path)
    assert any("src/pipeline/gone/" in e and "AGENTS.md" in e for e in errs)


def test_specs_dangling_flagged(tmp_path):
    spec = tmp_path / "docs" / "specs" / "web" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text("样式在 src/web/gone.css。\n", encoding="utf-8")
    assert any("src/web/gone.css" in e for e in check_live_doc_refs(tmp_path))


def test_notes_and_decisions_exempt(tmp_path):
    # 历史陈述与外部世界路径（如炉石拆包 lua 的 src/）是合法死链，不查
    for rel in ("docs/notes/a.md", "docs/decisions/implemented/process/a.md"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("当时在 src/oldplace/x.py。\n", encoding="utf-8")
    assert check_live_doc_refs(tmp_path) == []


def test_runtime_artifact_exempt(tmp_path):
    # 运行期按需产物（spec 描述其写入机制）存在性不作要求
    spec = tmp_path / "docs" / "specs" / "pipeline" / "card_text" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text("否则写 config/pending_changes.toml 欠账锚点并 fatal。\n", encoding="utf-8")
    assert check_live_doc_refs(tmp_path) == []


# ---- report_doc_code_staleness：非 git 环境优雅跳过 ----


def test_report_graceful_without_git(tmp_path):
    notes = tmp_path / "docs" / "notes"
    notes.mkdir(parents=True)
    (notes / "a.md").write_text("见 src/infra/pg.py 的 _verify_indexes。\n", encoding="utf-8")
    assert report_doc_code_staleness(tmp_path) == []
