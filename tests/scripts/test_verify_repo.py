"""verify_repo.check_todo_card_refs 单测：活卡引用可解析（断链病灶族门禁）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.verify_repo import check_todo_card_refs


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
