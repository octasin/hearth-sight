# LETTUCE_CHARGE (2779)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 80 条记录 (CARD_TAG 79 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 79 cards

## 机制

LETTUCE_CHARGE 是佣兵模式（Lettuce 为 Hearthstone Mercenaries 开发代号）中的"冲锋"关键字 tag。标记某张佣兵卡牌具有冲锋关键字。

dbf 中 79 条记录，值均为 1。其中 74 条 `isReferenceTag=1`（引用 tag，标记"此卡牌有冲锋关键字"用于 UI 显示），75 条 `isPowerKeywordTag=1`（强力关键字标记——在 UI 上有特殊展示权重）。两计数不一致是因为部分记录（约 4 条）仅具有其中一种属性。

KEYWORD_TEXT 中 `GLOBAL_KEYWORD_CHARGE_MERC` / `GLOBAL_KEYWORD_CHARGE_MERC_TEXT` 为游戏内显示的冲锋关键字文本。

此 tag 是静态关键字标记——仅在 dbf 中声明关键字存在，不执行冲锋的实际游戏逻辑。实际的冲锋效果（佣兵模式的回合制中如何体现"冲锋"——是否影响技能速度、行动顺序等）由服务端 power 脚本处理，客户端代码不可得。与标准模式 `CHARGE` (197) 相比，佣兵模式无"打出回合即可攻击"概念，冲锋机制推测不同，但具体差异客户端不可得。

写入方未在客户端代码中。tag 值对局中不变化（静态 dbf 属性）。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：879）
```csharp
// Token: 0x04010B2D RID: 68397
LETTUCE_CHARGE = 2779,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 79 | 79 张卡牌，值均为 1。`isReferenceTag=1`: 74 条，`isPowerKeywordTag=1`: 75 条（部分记录同时具有两种属性） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_CHARGE_MERC` / `GLOBAL_KEYWORD_CHARGE_MERC_TEXT`——佣兵模式"冲锋"关键词文本 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CHARGE | 197 | 标准模式冲锋关键字——功能对等物。标准模式 CHARGE 使随从打出回合即可攻击，佣兵版本机制推测不同但客户端不可确认 |
