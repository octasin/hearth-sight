"""Registry 写入读回守卫——人工字段保全的机械保证（W3 ②）。

管线再生成 registry 的写入流程：写 ``.tmp`` → 解析回来 → 本守卫断言"写前每个
非空人工字段的值逐键不变、非空总数不降"→ 全过了才允许调用方把活文件挪 ``.old``、
tmp 上位。合并或序列化有 bug 时宁可不写——活文件原地未动（事后兜底 ``.old`` 仍在）。
"""

from __future__ import annotations


class HumanFieldLoss(AssertionError):
    """人工字段在写入读回后丢失或被改——合并/序列化存在 bug。"""


def _nonempty(value) -> bool:
    return value not in (None, "", [])


def assert_human_fields_preserved(
    old_entries: dict, new_entries: dict, human_fields: list[str], label: str,
) -> int:
    """断言 new_entries 相对 old_entries 人工字段不丢失、不改值；返回写后非空人工字段数。

    old/new_entries 为 registry 的条目容器（card_asset_registry 的 fields.* /
    tag_registry 的 tags.*）。逐键断言已蕴含总数不降，总数检查是显式冗余保险
    （迁移计划原文语义）。
    """
    problems: list[str] = []
    old_total = 0
    for key, old_entry in old_entries.items():
        if not isinstance(old_entry, dict):
            continue
        for field in human_fields:
            old_val = old_entry.get(field)
            if not _nonempty(old_val):
                continue
            old_total += 1
            new_entry = new_entries.get(key)
            new_val = new_entry.get(field) if isinstance(new_entry, dict) else None
            if not _nonempty(new_val):
                problems.append(f"{label}[{key}].{field} 非空值丢失（原 {old_val!r}）")
            elif new_val != old_val:
                problems.append(f"{label}[{key}].{field} 值被改（{old_val!r} → {new_val!r}）")

    new_total = sum(
        1
        for entry in new_entries.values() if isinstance(entry, dict)
        for field in human_fields if _nonempty(entry.get(field))
    )
    if new_total < old_total:
        problems.append(f"{label} 非空人工字段总数下降（{old_total} → {new_total}）")

    if problems:
        raise HumanFieldLoss("；".join(problems))
    return new_total
