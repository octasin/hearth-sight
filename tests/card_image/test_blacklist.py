"""render_blacklist 加载语义。

意图源: docs/specs/pipeline/card_image/spec.md（渲染黑名单：崩溃卡修复
前的止损）+ render.py load_blacklist docstring——dbf_id 之外的字段
（evidence/note 等）透明忽略。
"""

from src.card_image.render import load_blacklist


def _write(tmp_path, body):
    p = tmp_path / "render_blacklist.toml"
    p.write_text(body, encoding="utf-8")
    return p


def test_load_returns_dbf_set_with_evidence_ignored(tmp_path):
    p = _write(tmp_path, (
        '[[entries]]\n'
        'dbf_id = 67890\n'
        'evidence = "v36.2.2.249896.248348/2026-08-20_00-13-15/batch_3_crash.log"\n'
        'note = "engine bug"\n\n'
        '[[entries]]\n'
        'dbf_id = 12345\n'
    ))
    assert load_blacklist(p) == {67890, 12345}


def test_load_missing_file_returns_empty(tmp_path):
    assert load_blacklist(tmp_path / "nope.toml") == set()
