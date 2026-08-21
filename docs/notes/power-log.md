# Power.log — 格式与信息边界

游戏事件级对局日志：`<game>/Logs/Hearthstone_YYYY_MM_DD_HH_MM_SS/Power.log`
（每次启动一个子目录）。2026-08-22 活体验证：本机 8-21 会话样本 348,295 行、
双前缀计数 132,548/132,837、`BACON_IN_COMBAT_PHASE` 46 次转场——与会话级
"一局 ~32 万行 / 42MB"的量级吻合（session 可能含多局）。

## 记录方式：双前缀

| 前缀 | 含义 |
|------|------|
| `GameState.DebugPrintPower()` | 客户端本地即时记录 |
| `PowerTaskList.DebugPrintPower()` | 服务器确认后的回放（晚几十~几百 ms） |

同一事件双份记录，解析时取其一即可。

## 动作类型词汇

| 动作 | 用途 |
|------|------|
| `CREATE_GAME` | 初始化，创建 GameEntity + Player 实体 |
| `FULL_ENTITY - Creating ID=N CardID=XXX` | 创建新实体，附全部 tag 初始值 |
| `FULL_ENTITY - Updating [entityName=…]` | 已有实体完整快照更新 |
| `SHOW_ENTITY` | 隐藏→可见（战斗阶段对手随从暴露） |
| `HIDE_ENTITY` | 可见→隐藏（战斗结束后对手随从回 SETASIDE） |
| `TAG_CHANGE Entity=X tag=YYY value=ZZZ` | 单 tag 变化 |
| `BLOCK_START/END BlockType=TRIGGER/ATTACK/POWER/…` | 关联变更打包 |
| `META_DATA Meta=DAMAGE/… Data=N` | 元数据（伤害值等） |

## BG 阶段流转与战斗标记

STEP（GameEntity tag）：`BEGIN_MULLIGAN`（选英雄）→ `MAIN_READY`（招募，
全玩家并行）→ `MAIN_START_TRIGGERS` → `MAIN_START` → `MAIN_ACTION` →
`MAIN_END` → `MAIN_CLEANUP` → `MAIN_NEXT` → 循环。状态 tag：`STATE`、
`STEP`、`NEXT_STEP`。

战斗期：`BACON_IN_COMBAT_PHASE=1/0` 切入切出；`BACON_CURRENT_COMBAT_
PLAYER_ID` 指向当前对战者（双方归 0 = 战斗结束）；淘汰时
`PLAYER_LEADERBOARD_PLACE` 更新。

## BG 关键 tag（选录）

- 玩家：`PLAYER_TECH_LEVEL`（酒馆等级）、`RESOURCES`/`MAXRESOURCES`（金币，
  上限常 99）、`BACON_PLAYER_EXTRA_GOLD_NEXT_TURN`、`NEXT_OPPONENT_PLAYER_ID`、
  `DAMAGE_DEALT_TO_HERO_LAST_TURN`、`PLAYSTATE`（WON/LOST）
- 随从：`CARDTYPE`（MINION/BATTLEGROUND_SPELL/BATTLEGROUND_TRINKET/…）、
  `ZONE`（DECK=商店 / HAND / PLAY / GRAVEYARD / SETASIDE / REMOVEDFROMGAME）、
  `ZONE_POSITION`（0-based 左起）、`TECH_LEVEL`、`BACON_TRIPLE_CANDIDATE`、
  `BACON_TRIPLE_UPGRADE_MINION_ID`
- 机制开关：`BACON_TRINKETS_ACTIVE` / `BACON_QUESTS_ACTIVE` / `BACON_BUDDY_ENABLED`
  / `BACON_DARK_GIFTS_ACTIVE` / `BACON_COMBAT_DAMAGE_CAP(_ENABLED)` / Duos 系列

## 信息边界

**能还原**：人类玩家全部操作（购买/出售/刷新/技能/升级）与招募结束时的完整
棋盘（ATK/HEALTH/位置/关键词 tag）；对手在战斗时刻的棋盘快照（SHOW_ENTITY
暴露，含 CardID）；战斗逐事件过程（每个 ATTACK BLOCK 的攻防/伤害/死亡）；
金币与承伤曲线；三连/发现/饰品/任务进度；最终排名；全部对手英雄与昵称。

**不能还原（战争迷雾）**：对手招募阶段决策（随从在 SETASIDE）；鲍勃商店刷了
什么；对手中间操作（战斗时只见结果快照）。

## 战斗机械追踪要点

- **复生陷阱**：复生不是新实体，是**同一 EntityID 状态重置**（死亡时
  HEALTH=0/ZONE=REMOVEDFROMGAME，随后属性恢复 ZONE=PLAY）——按
  ZONE→GRAVEYARD 计数死亡会**多算**复生随从；须区分"最终停留 GRAVEYARD"与
  "复生恢复"。
- **圣盾**：`DIVINE_SHIELD=1→0` 即实际被消耗；战斗前 =1 计数只是静态上限。
- **亡语衍生物**：战斗段内新增的 `FULL_ENTITY - Creating`（CARDTYPE=MINION）
  全是衍生物，附魔走 ENCHANTMENT + `ATTACHED` 指向宿主。
- **攻击序列**：`PROPOSED_ATTACKER/DEFENDER`（GameEntity）+ `ATTACKING/
  DEFENDING`（实体）+ `PREDAMAGE` → `META_DATA DAMAGE`；风怒看
  `NUM_ATTACKS_THIS_TURN`。

## 阵容强度可算性分层（功能可行性研究）

| 指标 | 数据来源 | 难度 |
|------|---------|------|
| 随从数 / 总攻血 / 关键词计数 | 战斗前 ZONE=PLAY 的 MINION tag 加总 | 简单 |
| 总输出伤害 | 全部 META_DATA DAMAGE 求和 | 简单 |
| 实际承伤 | 英雄 ARMOR+HEALTH 净减少 | 简单 |
| 复生"真实死亡"区分 | 跟踪 HEALTH=0 后序列（GRAVEYARD vs 恢复） | 中等 |
| 亡语衍生物数量/属性 | 战斗中新增 FULL_ENTITY(MINION) | 中等 |
| 战斗中 buff 净值 | 战斗段 ATK/HEALTH 净变化 | 中等 |
| 随从存活率 | 战前 MINION 数 − 战后 PLAY 存活数 | 中等 |
| 圣盾有效覆盖率 | 盾数 + 实际 1→0 消耗数 | 中等 |

**日志直接算不出的**：理论战斗力（嘲讽/圣盾价值取决于随机攻击顺序——日志
只有实际发生）；对手临时持有又卖掉的战吼工具人；酒馆法术使用时机（只见属性
结果）。

**核心洞察**：Power.log 给的是 combat **ground truth**（实际结果）而非纸面
战力——"战前静态预期 + 战后实际校准"的双向建模可行。

> 定位注：阵容强度分析为用户有意向、未排期的方向（2026-08-22），本节即其
> 可行性研究；不立 todo 卡（六周保鲜必死），立项时以本节为 groundwork。

来源: _import/claude-memory/reference_power_log_format.md +
reference_hearthstone_power_log_bg_reconstruction.md（两篇合并，2026-08-22
活体复验采纳；分析段经用户裁决保留——原为该功能预研）
