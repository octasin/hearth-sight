"""Condition 类型约定 — parser 产出、sql_builder 消费的接口契约。

TypedDict 只定义字段名与类型，不加运行时约束。parser 产出 dict，
sql_builder 按约定读取——不用改任何实现，此处定义即文档。

Condition 的 `type` 是完整左值标识，直接对应 handler 注册 key。
Condition 结构细节见 `specs/web/search/condition.md`。
"""

from typing import Any, Literal, NotRequired, TypeAlias, TypedDict


# ── Atom ─────────────────────────────────────────────────────────────


class NumberAtom(TypedDict):
    """所有 op 共用同一结构，不同 op 使用不同字段子集。

    - in / negated → ``values: list[int | None]``
    - gt / gte / lt / lte → ``value: int``
    - between → ``low: int`` + ``high: int``
    """

    op: Literal["in", "gt", "gte", "lt", "lte", "between"]
    negated: bool
    values: NotRequired[list[int | None]]
    value: NotRequired[int]
    low: NotRequired[int]
    high: NotRequired[int]


class LabelAtom(TypedDict):
    negated: bool
    labels: list[str]


class StringAtom(TypedDict):
    negated: bool
    format: Literal["substring", "exact", "regex"]
    value: str


# ── Condition ────────────────────────────────────────────────────────


class FulltextCondition(TypedDict):
    type: Literal["fulltext"]
    value: str
    resolve: NotRequired[list[dict[str, Any]]]


class TagNumberCondition(TypedDict):
    type: Literal["tag.number", "tag_raw.number"]
    tag_id: int
    values: tuple[tuple[NumberAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class TagEnumCondition(TypedDict):
    type: Literal["tag.enum"]
    tag_id: int
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class TagBitfieldCondition(TypedDict):
    type: Literal["tag.bitfield"]
    tag_id: int
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class TagBooleanCondition(TypedDict):
    type: Literal["tag.boolean"]
    tag_id: int
    value: bool
    resolve: NotRequired[list[dict[str, Any]]]


class CardAssetNumberCondition(TypedDict):
    type: Literal["card_asset.number"]
    db_column: str
    values: tuple[tuple[NumberAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class CardAssetStringCondition(TypedDict):
    type: Literal["card_asset.string"]
    db_column: str
    values: tuple[tuple[StringAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class CardAssetLocaleStringCondition(TypedDict):
    type: Literal["card_asset.locale_string"]
    db_column: str
    values: tuple[tuple[StringAtom, ...], ...]
    locale: NotRequired[str]
    resolve: NotRequired[list[dict[str, Any]]]


class CompositeLabelCondition(TypedDict):
    type: Literal["composite.label"]
    composite: str
    values: tuple[tuple[LabelAtom, ...], ...]
    sources: list[dict[str, Any]]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialClassesCondition(TypedDict):
    type: Literal["special.classes"]
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialRaceCondition(TypedDict):
    type: Literal["special.race"]
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialKeywordsCondition(TypedDict):
    type: Literal["special.keywords"]
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialRefKeywordsCondition(TypedDict):
    type: Literal["special.ref_keywords"]
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialSetCondition(TypedDict):
    type: Literal["special.set"]
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialStandardCondition(TypedDict):
    type: Literal["special.standard"]
    value: bool
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialWildCondition(TypedDict):
    type: Literal["special.wild"]
    value: bool
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialPlainTextCondition(TypedDict):
    type: Literal["special.plain_text"]
    values: tuple[tuple[StringAtom, ...], ...]
    locale: NotRequired[str]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialBaconRacePoolCondition(TypedDict):
    type: Literal["special.bacon_race_pool"]
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


class SpecialBannedBaconRacePoolCondition(TypedDict):
    type: Literal["special.banned_bacon_race_pool"]
    values: tuple[tuple[LabelAtom, ...], ...]
    resolve: NotRequired[list[dict[str, Any]]]


# ── 顶层 ─────────────────────────────────────────────────────────────


Condition: TypeAlias = (
        FulltextCondition
        | TagNumberCondition
        | TagEnumCondition
        | TagBitfieldCondition
        | TagBooleanCondition
        | CardAssetNumberCondition
        | CardAssetStringCondition
        | CardAssetLocaleStringCondition
        | CompositeLabelCondition
        | SpecialClassesCondition
        | SpecialRaceCondition
        | SpecialKeywordsCondition
        | SpecialRefKeywordsCondition
        | SpecialSetCondition
        | SpecialStandardCondition
        | SpecialWildCondition
        | SpecialPlainTextCondition
        | SpecialBaconRacePoolCondition
        | SpecialBannedBaconRacePoolCondition
)

Groups: TypeAlias = list[list[Condition]]
