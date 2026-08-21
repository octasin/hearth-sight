"""compare_oracle 源同步门禁单测：builders 全集哈希 / real 子集索引（含同名歧义与
完整性清单）/ 失配即拒——旧源审计 = 假安心的机械保证。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.compare_oracle import EXPECTED_REAL, check_source_sync


def _tool_tree(root: Path):
    (root / "tools/card_text_oracle/src/builders").mkdir(parents=True)
    (root / "tools/card_text_oracle/src/real").mkdir(parents=True)
    (root / "artifacts/card_text_cs").mkdir(parents=True)
    (root / "artifacts/full_cs").mkdir(parents=True)
    return (
        root / "tools/card_text_oracle/src/builders",
        root / "tools/card_text_oracle/src/real",
        root / "artifacts/card_text_cs",
        root / "artifacts/full_cs",
    )


def _write(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def test_sync_ok(tmp_path, monkeypatch):
    """全同步最小树：清单缩到场内文件 → 零问题。"""
    b, r, cs, full = _tool_tree(tmp_path)
    _write(b / "A.cs", "x")
    _write(cs / "A.cs", "x")
    for name in ("TextUtils.cs", "GameStrings.cs"):
        _write(r / name, "y")
        _write(full / name, "y")
    monkeypatch.setattr("scripts.compare_oracle.EXPECTED_REAL",
                        {"TextUtils.cs", "GameStrings.cs"})
    assert check_source_sync(tmp_path) == []


def test_builder_hash_mismatch_flagged(tmp_path):
    b, r, cs, full = _tool_tree(tmp_path)
    _write(b / "A.cs", "x1")
    _write(cs / "A.cs", "x2")
    errs = check_source_sync(tmp_path)
    assert any("改 ['A.cs']" in e for e in errs)


def test_builder_missing_and_extra_flagged(tmp_path):
    b, r, cs, full = _tool_tree(tmp_path)
    _write(b / "B.cs", "x")
    _write(cs / "A.cs", "x")
    errs = check_source_sync(tmp_path)
    assert any("缺 ['A.cs']" in e and "多 ['B.cs']" in e for e in errs)


def test_real_deleted_flagged(tmp_path):
    b, r, cs, full = _tool_tree(tmp_path)
    _write(r / "TextUtils.cs", "y")
    _write(full / "TextUtils.cs", "y")
    errs = check_source_sync(tmp_path)
    assert any("预期文件缺失" in e and "GameStrings.cs" in e for e in errs)


def test_real_full_cs_subdirectory_resolved(tmp_path):
    """full_cs 子目录布局（如 Assets/Global.cs）按名索引对账，不误报不存在。"""
    b, r, cs, full = _tool_tree(tmp_path)
    _write(r / "Global.cs", "g")
    _write(full / "Assets/Global.cs", "g")
    _write(r / "TextUtils.cs", "y")
    _write(full / "TextUtils.cs", "y")
    errs = [e for e in check_source_sync(tmp_path) if "Global.cs" in e and "不存在" in e]
    assert errs == []


def test_real_same_name_divergent_flagged(tmp_path):
    """同名多份且内容互异 = 歧义，必须人工指定而非静默放行。"""
    b, r, cs, full = _tool_tree(tmp_path)
    _write(r / "TextUtils.cs", "y")
    _write(full / "TextUtils.cs", "y")
    _write(full / "sub/TextUtils.cs", "divergent")
    errs = check_source_sync(tmp_path)
    assert any("同名多份" in e for e in errs)


def test_real_hash_drift_flagged(tmp_path):
    b, r, cs, full = _tool_tree(tmp_path)
    _write(r / "TextUtils.cs", "y1")
    _write(full / "TextUtils.cs", "y2")
    errs = check_source_sync(tmp_path)
    assert any("哈希不一致" in e for e in errs)
