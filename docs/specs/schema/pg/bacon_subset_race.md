# bacon_subset_race — PG 表定义

> 精确 DDL 镜像：`sql/schema/bacon_subset_race.sql`（对账基准，勿执行）；本文管语义（为什么/读写方）。冲突时以镜像为准。

`bacon_subset_race` 存储酒馆战棋种族池绑定 tag → 种族的映射（`BACON_SUBSET_*` → `TAG_RACE` race_id）。数据源是反编译 `EntityBase.cs` 的 `s_raceSubsetToRaceTable` 静态字典——**不是 CARD_RACE 资产**（资产实测仅 `m_ID`/`m_isRaceTagId` 两列，无 subset 字段）。全局映射表，无版本列，由 `pipeline/card_race/` 每版本 DROP TABLE + CREATE TABLE + INSERT 全量覆盖，`pipeline_meta`（`table_name = 'bacon_subset_race'`）登记版本。

不并入 `card_race` 本表的理由：card_race 的语义是 CARD_RACE 资产镜像，且 race_id 26（融合怪/ALL）在资产中 `m_isRaceTagId = 0` 被 card_race 管线过滤、无行——合表会破坏镜像语义。

## DDL

```sql
CREATE TABLE bacon_subset_race (
    subset_tag_id integer NOT NULL,
    race_id       integer NOT NULL,
    PRIMARY KEY (subset_tag_id)
);
```

## 列

| 列 | 类型 | 约束 | 来源 | 说明 |
|----|------|------|------|------|
| `subset_tag_id` | `INTEGER` | PK | `GAME_TAG.cs` 枚举 | BACON_SUBSET_* tag id（如 1591 = BACON_SUBSET_DRAGON） |
| `race_id` | `INTEGER` | NOT NULL | `TAG_RACE.cs` 枚举 | 对应种族（TAG_RACE 值，如 24 = DRAGON）。无 FK——card_race 每版本 DROP+CREATE，且 race_id 26 在 card_race 无行（见上） |

## 抽取规则（为什么机械可信）

- 源：`artifacts/full_cs/EntityBase.cs:25-75` 的 `Dictionary<GAME_TAG, TAG_RACE> s_raceSubsetToRaceTable`（该类型声明全库唯一，grep 实证 2026-08-25）；名字 → id 解析走 `GAME_TAG.cs` / `TAG_RACE.cs`。
- 守卫（与 card_race 管线 `step_extract_sort_order` 风格同构）：
  - 字典块恰 1 个（0 或 >1 即失败，防反编译格式漂移）；
  - 每对的两个枚举名必须解析到 id（防半解析）；
  - 覆盖守卫：GAME_TAG 枚举中所有 `BACON_SUBSET_*` 成员应被字典覆盖，孤儿成员 warning——新种族半上线窗口检测（判例：DRAENEI 已进 SortRaceList 数组但字典暂无条目，2026-08-25 实测）。
- 游戏侧同源行为：`GetRacesForTrinket()`（EntityBase.cs:1133）用同字典把饰品的 subset tag 映射成种族再按 `SortRaceList()` 游戏序渲染——本表是该路径的数据化，语义不是发明是复刻。
- 原型验证（2026-08-25，实验已 promote 删除）：12 对与当时 composites.toml sources 对账 PASS；模拟注入 BACON_SUBSET_DRAENEI 自动抽到 13 对；覆盖守卫捕获孤儿——裁决与验证记录见 decision 2026-08-25-bacon-race-pool-special。

## 消费者

| 模块 | 用途 |
|------|------|
| 搜索排序 sql_builder（special `race_pool` 分支） | 绑定 tag 经本表归一为 race_id，按 `card_race.sort_order` 游戏序排序；绑定 tag 集合不硬编码（`WHERE tag_id IN (SELECT subset_tag_id FROM bacon_subset_race)`） |
| 表格视图 common.py | build_race_pool 按本表游戏序构建 chips（替代原 BOUND_LABELS_ORDER 硬编码）；card_view_* PG 函数已随死代码清理删除（decision 2026-08-25-bacon-race-pool-special） |
| 详情面板 record/special.py + 搜索过滤 _special.py | infra 缓存（`src/server/infra/bacon_subset_race.py`，tag_enum 同模式）供 chips 游戏序与过滤反查 |
