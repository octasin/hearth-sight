# UNPLAYABLE_VISUALS (2798)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：此 tag 用于控制卡牌的"不可打出"视觉效果（灰显/暗化）。当卡牌在当前条件下无法被打出时，客户端对此卡牌应用灰显特效。

注意：客户端代码中实际触发不可打出视觉效果的是 `LITERALLY_UNPLAYABLE`（1020）tag——代码通过 `entity.HasTag(GAME_TAG.LITERALLY_UNPLAYABLE)` 判断，然后加载 `SpellType.UNPLAYABLE_VISUALS` 特效。`SpellType.UNPLAYABLE_VISUALS` 是 SpellType 枚举值，与 `GAME_TAG.UNPLAYABLE_VISUALS`（2798）是不同的枚举体系。

此 tag 在客户端代码中无任何 HasTag/GetTag/SetTag 调用，CARD_TAG 中无记录。推测此 tag 可能由服务端设置用于服务端内部逻辑，与同名的 SpellType 视觉特效是两套独立系统。

客户端具体消费路径不可得。写入方和行为均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1971）
```csharp
// Token: 0x04010D4F RID: 68943
UNPLAYABLE_VISUALS = 2798,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LITERALLY_UNPLAYABLE | 1020 | 客户端代码中通过此 tag 触发 `SpellType.UNPLAYABLE_VISUALS` 视觉特效。UNPLAYABLE_VISUALS (2798) 作为 GAME_TAG 可能用于服务端逻辑，LITERALLY_UNPLAYABLE (1020) 是客户端的视觉触发条件 |
