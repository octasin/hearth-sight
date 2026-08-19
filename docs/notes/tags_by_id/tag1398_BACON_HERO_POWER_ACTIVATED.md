# BACON_HERO_POWER_ACTIVATED (1398)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 17 条记录 (CARD_TAG 17)

## 机制

dbf 中有 17 张卡牌配置了 BACON_HERO_POWER_ACTIVATED，值均为 1。从名称推断，"BACON_HERO_POWER_ACTIVATED" 标记酒馆战棋（Bacon = Battlegrounds）中英雄技能是否已被激活。"ACTIVATED" 暗示这是一个布尔标记——推测用于战棋中追踪英雄技能是否在本回合中已使用/已激活，类似于标准模式中 HEROPOWER_ACTIVE 的概念。

写入由服务端控制，客户端无代码引用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：321）
```csharp
BACON_HERO_POWER_ACTIVATED = 1398,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 17 | 17 张卡牌，值均为 1——推测为布尔标记（1=已激活） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_POWER | 不详 | 同域——战棋英雄技能本体 tag（推测） |
