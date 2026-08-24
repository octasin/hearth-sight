"""Card asset + fulltext SQL handlers."""

from __future__ import annotations

from src.server.search.condition import (
    CardAssetLocaleStringCondition,
    CardAssetNumberCondition,
    CardAssetStringCondition,
    FulltextCondition,
)
from src.server.search.sql_builder import (
    Params,
    Ref,
    _join_and,
    _join_or,
    _locale_col,
    _number_atom_sql,
    _string_atom,
    _string_match,
    register,
)


@register("fulltext")
def _build_fulltext(
    cond: FulltextCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """跨名称/GUID/描述全文匹配。永远不带 resolve，ref 为默认 cr.m_id。"""
    value = cond["value"]
    like = params.bind(f"%{value}%")
    parts = [
        f"cr.m_name ->> 'zhCN' ILIKE %({like})s",
        f"cr.m_name ->> 'enUS' ILIKE %({like})s",
        f"ct.plain_text ->> 'zhCN' ILIKE %({like})s",
        f"ct.plain_text ->> 'enUS' ILIKE %({like})s",
        f"cr.m_noteminiguid ILIKE %({like})s",
    ]
    if value.isdigit() or (value.startswith("-") and value[1:].isdigit()):
        dbf = params.bind(int(value))
        parts.append(f"cr.m_id = %({dbf})s")
    return _join_or(parts), {"card_text"}


@register("card_asset.number")
def _build_card_asset_number(
    cond: CardAssetNumberCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """直读 card_asset_data 列的数值比较。

    跳转链内（非默认 ref）包 EXISTS 在目标卡行上重查 card_asset_data。
    """
    col = f"{_col_prefix(ref)}.{cond['db_column']}"
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls = [
            _number_atom_sql(atom, col, params)
            for atom in atom_group
        ]
        atom_sqls.append(_join_and(group_sqls))
    return _wrap_ref(ref, _join_or(atom_sqls)), set()


@register("card_asset.string")
def _build_card_asset_string(
    cond: CardAssetStringCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """直读 card_asset_data 列的字符串匹配。跳转链内同上包 EXISTS。"""
    col = f"{_col_prefix(ref)}.{cond['db_column']}"
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls = [
            _string_atom(atom, col, params)
            for atom in atom_group
        ]
        atom_sqls.append(_join_and(group_sqls))
    return _wrap_ref(ref, _join_or(atom_sqls)), set()


@register("card_asset.locale_string")
def _build_card_asset_locale_string(
    cond: CardAssetLocaleStringCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """直读 card_asset_data locale_string 列的字符串匹配。跳转链内同上包 EXISTS。"""
    locale = cond.get("locale")
    locales = ["zhCN", "enUS"] if locale is None else [_locale_col(locale)]
    col_prefix = f"{_col_prefix(ref)}.{cond['db_column']}"
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            parts = [
                _string_match(atom["format"], atom["value"], f"({col_prefix} ->> '{loc}')", params)
                for loc in locales
            ]
            locale_sql = _join_or(parts)
            if atom["negated"]:
                locale_sql = f"NOT ({locale_sql})"
            group_sqls.append(locale_sql)
        atom_sqls.append(_join_and(group_sqls))
    return _wrap_ref(ref, _join_or(atom_sqls)), set()


def _col_prefix(ref: Ref) -> str:
    """asset 谓词的列引用前缀：默认主表 cr，跳转链内子查询别名 ha。"""
    return "cr" if ref.is_default else "ha"


def _wrap_ref(ref: Ref, predicate: str) -> str:
    """默认 ref 直用谓词；跳转链内包 EXISTS 按 ref 指到的目标卡重查。"""
    if ref.is_default:
        return predicate
    return (
        f"EXISTS (SELECT 1 FROM card_asset_data ha "
        f"WHERE ha.version_id = {ref.alias}.version_id "
        f"AND ha.m_id = {ref.alias}.{ref.column} "
        f"AND {predicate})"
    )
