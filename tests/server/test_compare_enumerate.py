"""compare 枚举层——四桶判定（unchanged = both \\ modified）。

意图源: docs/specs/web/compare/spec.md §变更分桶（2026-08-22 用户裁决
「不变」应该显示，四桶构成 s_from ∪ s_to 的完全划分）。

假游标按 SQL 前缀分发六类查询（物理存在 ×2 / 可见性 ×2 / 修改判定 ×4），
不连库——本文件钉的是桶代数：物理与规则两种增删语义下 unchanged 的
归桶，不是 SQL 语义（SQL 归真库对账）。"""

from src.server.api.compare.enumerate import enumerate_changes

_FROM, _TO = 101, 102

# 视图条件用最小真条件（tag.boolean：无 JOIN、无注册表依赖），
# 只为让 _visible_ids 走真实 build_where 路径
_VIEW_CONDITIONS = [[{"type": "tag.boolean", "tag_id": 203, "value": True}]]


class FakeCur:
    """按 SQL 前缀分发的假游标。

    physical / visible: {version_id: list[m_id]}；modified:
    {"tag"|"set"|"text"|"asset": list[dbf_id]}。visible=None 表示无视图，
    出现可见性查询即断言失败。"""

    def __init__(self, physical, modified, visible=None):
        self._physical = physical
        self._visible = visible
        self._modified = modified
        self._rows: list[tuple] = []

    def execute(self, sql, params=None):
        if sql.startswith("SELECT m_id FROM card_asset_data WHERE"):
            rows = self._physical[params[0]]
        elif sql.startswith("SELECT cr.m_id FROM card_asset_data cr"):
            assert self._visible is not None, "无视图不应出现可见性查询"
            rows = self._visible[params["version_id"]]
        elif sql.startswith(("SELECT DISTINCT t.dbf_id FROM card_tag t",
                             "SELECT s.dbf_id FROM card_set s",
                             "SELECT t.dbf_id FROM card_text t",
                             "SELECT a.m_id FROM card_asset_data a")):
            # 修改判定四查询都带 dbf_id = ANY(%(both)s)——罐头行按 both
            # 过滤，镜像真实 SQL 的修改候选约束
            dim = ("tag" if "card_tag" in sql else "set" if "card_set" in sql
                   else "text" if "card_text" in sql else "asset")
            both = set(params["both"])
            rows = [m for m in self._modified[dim] if m in both]
        else:
            raise AssertionError(f"意外 SQL: {sql}")
        self._rows = [(m,) for m in rows]

    def fetchall(self):
        rows = self._rows
        self._rows = []
        return rows


def _no_change():
    return {"tag": [], "set": [], "text": [], "asset": []}


# ── 物理语义（view 为空，可见性 = 物理存在）─────────────────────────


def test_physical_semantics_four_buckets():
    """物理增删 + 四表变化：both 中无变化者落 unchanged，四桶完全划分。"""
    cur = FakeCur(
        physical={_FROM: [1, 2, 3, 4], _TO: [2, 3, 4, 5]},
        modified={"tag": [3], "set": [], "text": [4], "asset": []},
    )
    r = enumerate_changes(cur, _FROM, _TO, None)
    assert r["added"] == [5]
    assert r["removed"] == [1]
    assert r["modified"] == [3, 4]
    assert r["unchanged"] == [2]
    # 完全划分：四桶不交且并 = s_from ∪ s_to（view 空 = 物理并集）
    buckets = [set(r[k]) for k in ("added", "removed", "modified", "unchanged")]
    assert set().union(*buckets) == {1, 2, 3, 4, 5}
    assert sum(len(b) for b in buckets) == 5


def test_each_modified_dimension_excludes_unchanged():
    """tag/set/text/asset 任一维变化都把卡从 unchanged 挪进 modified。"""
    for dim in ("tag", "set", "text", "asset"):
        cur = FakeCur(
            physical={_FROM: [7], _TO: [7]},
            modified={**_no_change(), dim: [7]},
        )
        r = enumerate_changes(cur, _FROM, _TO, None)
        assert r["modified"] == [7], dim
        assert r["unchanged"] == [], dim


def test_empty_intersection_no_modified_queries():
    """两侧无共同可见卡：四桶里 modified/unchanged 空，且修改判定查询不发出。"""
    cur = FakeCur(
        physical={_FROM: [1], _TO: [2]},
        modified=_no_change(),
    )
    r = enumerate_changes(cur, _FROM, _TO, None)
    assert r["added"] == [2]
    assert r["removed"] == [1]
    assert r["modified"] == []
    assert r["unchanged"] == []


# ── 规则语义（视图条件非空，可见性 ⊊ 物理存在）───────────────────────


def test_rule_semantics_unchanged():
    """规则增删：数据无变化但可见性翻转的卡不进 unchanged。"""
    cur = FakeCur(
        # 1-4,6 两边都物理存在；可见性翻转走视图集合
        physical={_FROM: [1, 2, 3, 4, 6], _TO: [1, 2, 3, 4, 6]},
        visible={_FROM: [1, 2, 3, 6], _TO: [2, 3, 4, 6]},
        modified={"tag": [1, 3], "set": [], "text": [], "asset": []},
    )
    r = enumerate_changes(cur, _FROM, _TO, _VIEW_CONDITIONS)
    # 1: 仅 from 可见 → 规则移除（即使 tag 变化也不算 modified）
    # 4: 仅 to 可见 → 规则新增
    # 3: 双侧可见 + tag 变化 → modified
    # 2, 6: 双侧可见无变化 → unchanged
    assert r["added"] == [4]
    assert r["removed"] == [1]
    assert r["modified"] == [3]
    assert r["unchanged"] == [2, 6]


def test_rule_semantics_physical_and_rule_removed_both():
    """物理移除与规则移除同帧：unchanged 只认双侧可见卡。"""
    cur = FakeCur(
        physical={_FROM: [1, 2, 3], _TO: [2, 3]},  # 1 物理移除
        visible={_FROM: [1, 2, 3], _TO: [3]},  # 2 规则移除（1 在 to 不可见因物理缺席）
        modified=_no_change(),
    )
    r = enumerate_changes(cur, _FROM, _TO, _VIEW_CONDITIONS)
    assert r["removed"] == [1, 2]
    assert r["unchanged"] == [3]
    assert r["added"] == []
    assert r["modified"] == []
