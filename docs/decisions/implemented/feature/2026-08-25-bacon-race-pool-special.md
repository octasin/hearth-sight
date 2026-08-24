# Decision: 种族池双字段 special 化 + bacon_subset_race 表驱动游戏序

Status: implemented

## Problem

`酒馆·种族绑定`（12 个 BACON_SUBSET_* boolean tag）与`酒馆·禁用种族`（4 个槽位
enum tag，值=TG_RACE race_id）原为 composites.toml 复合字段，排序走 CONCAT_WS
文本字典序（unicode 序）——块内聚类是目的、块间顺序是副作用，用户裁决"这个设计
看起来不太对劲"（2026-08-22）。且三处消费面各持一套顺序：composites sources 序
（=tag id 升序，详情页）、硬编码游戏序（表格视图 CASE 阶梯）、unicode 序（搜索
行块序）。种族池集合版本间不稳定（德莱尼已进 card_race.sort_order 但无绑定 tag；
图腾/融合怪 v322 挂 0），任何手写顺序清单都会发霉。

## Decision

- **双字段 special 化，字段不合并**：`bacon_race_pool` / `banned_bacon_race_pool`
  （special_fields.toml），原 composite 定义删除（composites.toml 只剩时空扭曲）。
  绑定与禁用是真对偶关系（在局才出现 / 在局则禁用），合并字段名只会把区分成本
  从字段名挪进值语法（用户裁决 2026-08-25，三角度对比后拍板：搜索角度单字段
  negation 语义冲突 + 同字段 AND 表达力丢失压倒性；表格死列优势可由 per-view
  删列等价达成；card_details 展示层本来就是合并点）。
- **新表 `bacon_subset_race`（subset_tag_id PK, race_id）**：管线从反编译
  EntityBase.cs `s_raceSubsetToRaceTable` 字典机械抽取（全库唯一声明；守卫：恰 1
  块 / 全名字可解析 / BACON_SUBSET_* 覆盖 warning——新种族半上线窗口检测）。
  card_race 管线同 step 双表写入，pipeline_meta 双行登记。绑定 tag 集合在
  SQL/Python 两侧全部表驱动，零硬编码——德莱尼式更新自动跟进（模拟注入验证：
  抽取原型 PASS，lab/2026-08-25-race-pool-redesign-survey）。
- **排序统一游戏序**：sql_builder 两个 special 排序分支，LATERAL 单次扫描聚合
  sort_order 数组（+race_id 数组二级），中立/无禁用=空数组排最前（旧 unicode
  序下中立的巧合位次变成显式语义）。语义即客户端 `GetRacesForTrinket()` 的既有
  路径（subset tag→race_id→SortRaceList），复刻而非发明。
- **展示三面同序**：详情页 record/special.py 两解析器（游戏序 + fallback 中立）、
  表格视图 common.build_race_pool 接 bacon_subset_race 缓存（删 Python 侧
  BOUND_LABELS_ORDER 硬编码）、card_views.toml order_by 换 `source = "special"`。
- **死列清理**：禁用种族列载体只有英雄 9/畸变 17/奖励 2（v322 实测），11 处列配置
  删 8 处（minions/spells/trinkets/buddies/quests/skin/timewarp/dark_gift 的
  table_config + Python 模块行 + TAG_IDS），保留 heroes/anomaly/rewards 三处活列。
- **标签 variant 用 `s_raceNamesBattlegrounds`**（26=融合怪；s_raceNames 26=全部，
  酒馆语境不适用）。
- **删除 compute.py + test_compute**：死代码且已坏（composites.toml `[[fields]]`
  数组上 `.items()` 加载即 AttributeError）——"合并需要每卡引擎"的保留理由不成立，
  真引擎是 record/composite.py（缓存+resolver）与 sql_builder 直查。git 考古可复原。

## Alternatives considered

**合并单一字段"种族池关系"（值承载极性）**——用户首轮意向，三角度对比后放弃：
单字段值域要发明语法承载绑定/禁用极性（复合值膨胀或 negation 复用），`!龙` 与
既有"非"语义冲突，67553 型双关系卡（绑 2 禁 1）无法同字段 AND；表格侧省列收益
由 per-view 删死列等价达成。

**composite 体系内扩展（race_keyed 标志）**——否决：无复用性（全仓仅这两个字段
需要种族语义），且给通用 tag 粘合器注入领域概念、同一标志在 label_set/enum_set
语义漂移。special 体系本就为"无法用 sources 描述的字段"而设，special.race 已趟出
sort_order+race_id 模式。P4-⑥ 否决的"硬编码 special"指写死，special 分支读表
不撞该裁决。

**composites.toml sources 加显式序号（方案 b）**——否决：种族池集合版本间不稳定
（德莱尼判例），手写序号必发霉；sort_order 与映射均可机械抽取，手写无独有优势。

**card_race 加列存映射**——否决：card_race 的 spec 语义是 CARD_RACE 资产镜像
（资产实测仅 m_ID/m_isRaceTagId 两列），且 race_id 26 在资产中 isRaceTagId=0 被
过滤、无行可挂。

## Consequences

- 搜索块序从 unicode 字典序变游戏序（亡灵→元素→…），中立从"unicode 巧合第一"
  变显式空数组第一；块内多绑卡按首种族游戏序聚簇。
- `酒馆·种族绑定:中立` 搜索语义升格为显式支持（NOT EXISTS 全部 subset tag，
  对偶 composite 时代 fallback）。
- 禁用槽位 tag id（2703/3131-3133）仍硬编码于 special 代码——游戏无机械源
  （special.race 硬编码 tag 200 先例）；新增"禁用种族5"槽位需扩
  `_BANNED_RACE_TAG_IDS` 与排序分支 IN 清单（specials.md 已记）。
- **card_view_* PG 表函数删除**（用户裁决 2026-08-25，随种族池改造连带）：
  本轮改造使 SQL 侧字段与 Python 生产路径漂移，暴露其死代码本质——15/15 视图
  Python 覆盖后 fallback 永不触发（compare 路径更是从无 fallback）。库内 14
  函数 DROP + `sql/functions/` 文件删除，git 考古可复原；table_search 的
  降级分支改为显式报错。"SQL 兜底是假韧性"——漂移的兜底比没有兜底更危险。
- spec↔code 脱节收口：search spec 排序节的 composite.label"不支持"行（与代码
  相悖的过时记载）随本轮改正。

不适用范围: 构筑模式种族（special.race，tag 200 + isRaceTag 族）——本决策仅覆盖
酒馆池关系；时空扭曲类型仍为 composite（无种族语义，文本序无碍）。
