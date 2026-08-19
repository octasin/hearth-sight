# 卡图导出：卡牌类型支持

`TAG_CARDTYPE`（tag 202）决定一张卡能否通过 AlphaTool 渲染导出卡图。

## 排除的类型

这些类型无法渲染或渲染结果无意义，生成 `change_card.json` 时应跳过：

| 类型 | tag 202 值 | 原因 |
|------|-----------|------|
| `ENCHANTMENT` | 6 | 附魔，渲染产出为卡背（非时序问题，手动导出也失败） |
| `TOKEN` | 9 | 衍生物，当前 PG 无此类数据 |
| `GAME_MODE_BUTTON` | 12 | UI 按钮，渲染产出为卡背（非时序问题） |
| `MOVE_MINION_HOVER_TARGET` | 22 | 拖动目标指示，渲染产出为卡背（非时序问题） |

## 可导出的类型

| 类型 | tag 202 值 | 备注 |
|------|-----------|------|
| `HERO` | 3 | 需要 `useHeroStyle: true` |
| `MINION` | 4 | |
| `SPELL` | 5 | |
| `WEAPON` | 7 | |
| `HERO_POWER` | 10 | |
| `LETTUCE_ABILITY` | 23 | 佣兵技能 |
| `BATTLEGROUND_HERO_BUDDY` | 24 | 酒馆伙伴 |
| `LOCATION` | 39 | 地标 |
| `BATTLEGROUND_QUEST_REWARD` | 40 | 任务奖励 |
| `BATTLEGROUND_SPELL` | 42 | 酒馆法术 |
| `BATTLEGROUND_ANOMALY` | 43 | 异常 |
| `BATTLEGROUND_TRINKET` | 44 | 饰品 |
| `PET` | 45 | 宠物。需要 `-autoexport` 有 2s 延迟才能正确渲染，此前被误判为不可用 |

## -autoexport 时序要求

`HERO`、`BATTLEGROUND_TRINKET`、`PET` 三种类型对游戏初始化时序敏感——`AlphaTool.Start()` 立即触发导入时资产未加载完，导致 NRE 或 TakeObjectSnapshot 返回 null。

AlphaTool 模板中 `ImportJsonSelectAndRun()` 开头已加入 2 秒等待 + DefLoader 检查，修复了此问题。手动模式（游戏完全初始化后点"导入JSON"）不受影响。

## 测试方法

2026-06-22 实测：16 种类型（TOKEN 除外）各取 1 张卡，`useBattlegroundsStyle=false, useHeroStyle=false`，批量渲染。测试 JSON 见 `lab/sandbox/offline-export/examples/type_audit.json`，产出在 `lab/output/type_audit/`。
