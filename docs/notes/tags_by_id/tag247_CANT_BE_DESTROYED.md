# CANT_BE_DESTROYED (247)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 4 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 4 cards

## 机制

从名称和 dbf 数据推断：此 tag 标记实体"不能被消灭（Destroy）"。4 张卡牌在 CARD_TAG 中静态携带此 tag，值均为 1，均非引用 tag（直接定义）。与 IMMUNE (240) 的关键区别：CANT_BE_DESTROYED 仅阻止消灭效果，实体仍可受伤害（生命值可降到 0 以下），只是不会因此死亡。与 CANT_BE_REMOVED_FROM_GAME (242) 互补：247 防消灭，242 防移出游戏，两者覆盖实体被强制离场的两条主要路径。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：903）
```csharp
CANT_BE_DESTROYED = 247,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 4 | 全部值为 1，布尔型标记；0 条 isReferenceTag（全部为直接定义） |

**值分布**：`{1: 4}` — 仅布尔型标记，值为 1 表示"不能被消灭"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_REMOVED_FROM_GAME | 242 | 互补——247 防消灭，242 防移出游戏，两者覆盖强制离场的两条路径 |
| IMMUNE | 240 | 上位替代——IMMUNE 额外免疫所有伤害和指定效果 |
| HERO_CANT_BE_DESTROYED | 4439 | 英雄专用版本——功能相同但作用于英雄实体 |
