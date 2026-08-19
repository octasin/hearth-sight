# SPELLPOWER_FEL (1951)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 67 条记录 (CARD_TAG.json, KEYWORD_TEXT.json, MODIFIED_LETTUCE_ABILITY_CARD_TAG.json) | `_query_card_tag.py` → 60 cards

## 机制

邪能法术伤害——此 tag 配置在卡牌上，表示该卡牌提供邪能（FEL）派系的法术伤害加成。与通用的 SPELLPOWER (192) 不同，此 tag 只对邪能法术生效。

这是**静态配置 tag**（卡牌 dbf 属性），区别于 CURRENT_SPELLPOWER_FEL (1942) 的**运行时累加 tag**。前者定义"这张卡牌提供邪能法术伤害"，后者记录"玩家当前累计有多少邪能法术伤害"。客户端通过 `HasTag(SPELLPOWER_FEL)` 判断，服务端据此更新 CURRENT_SPELLPOWER_FEL 的值。

`GetSpellSchool()` 方法使用此 tag 判断卡牌偏向哪个法术派系。`HasSpellPower()` 将此 tag 与所有法术伤害 tag 并列检查。KEYWORD_TEXT 提供游戏内显示文本："Fel Spell Damage"，键名 `GLOBAL_KEYWORD_SPELLPOWER_FEL`。

此 tag 还是 SPELLPOWER 系列中唯一在佣兵模式（Mercenaries/Lettuce）中有记录的一个——MODIFIED_LETTUCE_ABILITY_CARD_TAG 中有 6 条佣兵技能修改记录引用了此 tag。

### 值的来源

值由 dbf 静态配置——60 张卡牌在 CARD_TAG 中配置了此 tag，值统一为 1（布尔型）。其中 49 条为 `isReferenceTag: 1`，15 条为 `isPowerKeywordTag: 1`。另有 6 条佣兵模式记录。写入方由服务端控制，客户端只读。

### 生命周期

此 tag 为静态属性——对局中不会改变。卡牌在构造时即带有此 tag，值由 dbf 确定。

## 代码引用

### EntityBase.cs — `GetSpellSchool()` / `HasSpellPower()`（行：732, 746）

```csharp
// GetSpellSchool():
if (this.HasTag(GAME_TAG.SPELLPOWER_FEL))
{
    return TAG_SPELL_SCHOOL.FEL;
}

// HasSpellPower():
return this.HasTag(GAME_TAG.SPELLPOWER) || ... || this.HasTag(GAME_TAG.SPELLPOWER_FEL) || ...;
```

### TooltipPanelManager.cs — spellpower 标签数组（行：2411-2420）

```csharp
private static readonly GAME_TAG[] spellpowerTags = new GAME_TAG[]
{
    // ... SPELLPOWER, ARCANE, FIRE, FROST, NATURE, HOLY, SHADOW ...
    GAME_TAG.SPELLPOWER_FEL,
    GAME_TAG.SPELLPOWER_PHYSICAL
};
```

### RewindGameSpellController.cs — 回滚保护列表（行：211-219）

```csharp
GAME_TAG.SPELLPOWER_FEL,
GAME_TAG.SPELLPOWER_PHYSICAL,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 通用法术伤害，优先级高于派系专用 |
| CURRENT_SPELLPOWER_FEL | 1942 | 运行时累加版本 |
| CURRENT_TEMP_SPELLPOWER_FEL | 2251 | 临时邪能法术强度 |
| SPELLPOWER_ARCANE | 1945 | 同系列——奥术 |
| SPELLPOWER_FIRE | 1946 | 同系列——火焰 |
| SPELLPOWER_FROST | 1947 | 同系列——冰霜 |
| SPELLPOWER_NATURE | 1948 | 同系列——自然 |
| SPELLPOWER_HOLY | 1949 | 同系列——神圣 |
| SPELLPOWER_SHADOW | 1950 | 同系列——暗影 |
| SPELLPOWER_PHYSICAL | 1952 | 同系列——物理 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无邪能法术伤害属性 |
| 1 | 有邪能法术伤害（卡牌提供邪能派系法术强度加成） |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 60 | 值统一为 1，isReferenceTag 49 条，isPowerKeywordTag 15 条 |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLPOWER_FEL`，工具提示文本 "Fel Spell Damage" |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 6 | 佣兵模式技能修改记录，值统一为 1 |

共 67 条记录，来自 3 个不同的 dbf 来源。邪能法术强度是唯一横跨标准模式和佣兵模式的派系专用法术强度 tag。
