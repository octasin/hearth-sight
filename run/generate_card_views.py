"""card_views.toml 生成脚本 —— 将 search_like 解析为结构化 conditions。

用法: uv run python run/generate_card_views.py
效果: 读取 config/card_views.toml，对每个 view 的 search_like 调用 search parser，
      生成 groups → conditions 语法树，写回 TOML（删除 search_like）。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tomllib
import tomli_w

from src.server.search.parser import parse


def _flatten_values(values: tuple) -> dict:
    """将单 atom 单 AND 组的 values 展平为内联字段。

    values = ((atom,),) → 返回 atom 的字段 dict。
    多 OR/AND 分支时报错——views 不应出现。
    """
    if len(values) != 1:
        raise ValueError(f"values 有 {len(values)} 个 OR 分支，views 不支持")
    and_group = values[0]
    if len(and_group) != 1:
        raise ValueError(f"values AND 组有 {len(and_group)} 个 atom，views 不支持")
    return dict(and_group[0])


def _cond_to_toml(cond: dict) -> dict:
    """单个 Condition → TOML 友好 dict。"""
    ct = cond["type"]
    out: dict = {"type": ct}

    # ── 共用字段 ──
    if "tag_id" in cond:
        out["tag_id"] = cond["tag_id"]
    if "resolve" in cond:
        out["resolve"] = cond["resolve"]

    # ── boolean（无 values） ──
    if ct in ("tag.boolean", "special.standard", "special.wild"):
        out["value"] = cond.get("value")

    # ── label / number / string → values 展平 ──
    elif "values" in cond:
        atom = _flatten_values(cond["values"])
        out.update(atom)

    return out


def _group_to_toml(group: list[dict]) -> dict:
    """一个 AND 组 → {conditions: [...]}。"""
    return {"conditions": [_cond_to_toml(c) for c in group]}


def generate() -> None:
    src = ROOT / "config" / "card_views.toml"
    with open(src, "rb") as f:
        data = tomllib.load(f)

    for cat in data.get("categories", []):
        for view in cat.get("views", []):
            sl = view.pop("search_like", None)
            if sl is None:
                continue

            # search_like 中 & 连接的是同组 AND condition
            # 先按 & 切分，再作为同一 OR 组内的多个 unit
            units = [u.strip() for u in sl.split("&")]
            groups, diag = parse([units])

            if diag["rejected"] > 0:
                raise RuntimeError(
                    f"解析失败 [{cat['id']}/{view['id']}]: {diag['warnings']}"
                )

            view["groups"] = [_group_to_toml(g) for g in groups]

    with open(src, "wb") as f:
        tomli_w.dump(data, f)

    print(f"已生成 {src}")


if __name__ == "__main__":
    generate()
