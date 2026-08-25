"""compare chip 列 changed 判据单测 — 先比 raw（K_raw 约定）再套壳。

判据不落在展示 HTML 上：raw 等值 ⇒ changed=False（合并单格）；
raw 不等 ⇒ changed=True（拆灰/正常双格）。未接线 K_raw 的视图回退 HTML 等值。
"""

from src.server.api.compare.api import _build_compare_row

CHIP_COL = {"key": "rarity", "kind": "chip", "split": True, "html": True}
CLS_COL = {"key": "class", "kind": "chip", "split": True, "html": True}


def _row(html, raw=None, key="rarity"):
    r = {key: html}
    if raw is not None:
        r[f"{key}_raw"] = raw
    return r


def test_raw_equal_unchanged():
    out = _build_compare_row(
        [CHIP_COL], 1, _row('<span class="x">传说</span>', 5), _row('<span class="x">传说</span>', 5)
    )
    assert out["rarity"]["changed"] is False


def test_raw_diff_changed_even_when_html_identical():
    """判据在套壳前：HTML 恰好相同但 raw 不同仍判变化（如样式重排不可再误报，反之不可漏报）。"""
    out = _build_compare_row(
        [CHIP_COL], 1, _row("<span>传说</span>", 5), _row("<span>传说</span>", 6)
    )
    assert out["rarity"]["changed"] is True


def test_raw_none_vs_value_is_change():
    out = _build_compare_row([CHIP_COL], 1, _row("<span></span>", None), _row("<span>传说</span>", 5))
    assert out["rarity"]["changed"] is True


def test_unwired_falls_back_to_html_equality():
    out_same = _build_compare_row([CHIP_COL], 1, _row("<span>A</span>"), _row("<span>A</span>"))
    out_diff = _build_compare_row([CHIP_COL], 1, _row("<span>A</span>"), _row("<span>B</span>"))
    assert out_same["rarity"]["changed"] is False
    assert out_diff["rarity"]["changed"] is True


def test_single_side_not_changed():
    out = _build_compare_row([CHIP_COL], 1, None, _row("<span>传说</span>", 5))
    assert out["rarity"]["changed"] is False
    assert out["rarity"]["to"] == "<span>传说</span>"


def test_class_raw_domains_do_not_collide():
    """multi-class 位掩码 3 与单职业值 3 数值撞域——(域, 值) 元组区分。"""
    out = _build_compare_row(
        [CLS_COL], 1, _row("<span>x</span>", (0, 3), key="class"), _row("<span>y</span>", (1, 3), key="class")
    )
    assert out["class"]["changed"] is True
    out2 = _build_compare_row(
        [CLS_COL], 1, _row("<span>x</span>", (1, 3), key="class"), _row("<span>y</span>", (1, 3), key="class")
    )
    assert out2["class"]["changed"] is False


def test_plain_value_change_wraps_in_diff_chips():
    """chip 列的纯值变化（如酒馆份数数字）→ 红/绿 diff chip 对放 to 侧（合并单格显示）。"""
    out = _build_compare_row([CHIP_COL], 1, _row("16"), _row("13"))
    v = out["rarity"]
    assert v["changed"] is True
    assert "diff-old" in v["to"] and ">16<" in v["to"]
    assert "diff-new" in v["to"] and ">13<" in v["to"]
    assert v["from"] == ""


def test_plain_value_unchanged_stays_plain():
    out = _build_compare_row([CHIP_COL], 1, _row("16"), _row("16"))
    assert out["rarity"]["changed"] is False
    assert out["rarity"]["to"] == "16"


def test_html_chip_change_not_double_wrapped():
    """值本身已是 chip HTML 时不套壳（沿用灰/正常拆格）。"""
    out = _build_compare_row([CHIP_COL], 1, _row('<span class="x">a</span>'), _row('<span class="x">b</span>'))
    assert out["rarity"]["changed"] is True
    assert out["rarity"]["to"] == '<span class="x">b</span>'
