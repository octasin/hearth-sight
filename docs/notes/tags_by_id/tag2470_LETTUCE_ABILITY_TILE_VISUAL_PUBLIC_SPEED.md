# LETTUCE_ABILITY_TILE_VISUAL_PUBLIC_SPEED (2470)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：控制佣兵模式中技能 tile 的速度值可视性——决定技能的速度等级是否公开显示给对手。

佣兵模式中每个技能有速度等级（快/中/慢），影响行动顺序。此 tag 推测标记某个技能的速度信息是否公开可见（双方玩家都能看到），而非仅己方可见。

CARD_TAG 中无记录，推测此 tag 的值由服务端运行时根据技能配置设定，或从未被实际使用、仅为代码预留的枚举值。写入方和行为均由服务端控制，客户端代码不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2099）
```csharp
// Token: 0x04010D8F RID: 69007
LETTUCE_ABILITY_TILE_VISUAL_PUBLIC_SPEED = 2470,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY | 1697 | 同属佣兵技能 tile 视觉控制系列——控制仅己方可见的 tile 显示 |
| LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE | 1698 | 同属佣兵技能 tile 视觉控制系列——控制全战场可见的 tile 显示 |
