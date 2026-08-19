# RUSH (791)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 884 records (CARD_TAG + KEYWORD_TEXT + MODIFIED_LETTUCE + SUBSET_RULE) | `_query_card_tag.py` → 868 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

RUSH 是炉石的核心关键词，标记一个随从在被打出的当回合可以立即攻击敌方随从（但不能攻击敌方英雄）。与 CHARGE（冲锋）不同，RUSH 随从打出的第一回合不能攻击英雄。

`EntityBase.HasRush()` 是客户端唯一的编程式消费接口，直接返回 `HasTag(RUSH)`。此外，两个 PvE Boss 脚本使用 RUSH：`RewindGameSpellController` 将 RUSH 列入关键词列表用于"倒带"法术效果，`TRL_Dungeon_Boss_203h` 在对手打出 RUSH 随从时播放特定的 Boss 语音。

868 张卡牌在 CARD_TAG 中静态携带 RUSH=1。其中有 365 条是 isReferenceTag（从其他卡牌引用），534 条是 isPowerKeywordTag（作为关键词显示）。实际游戏行为（攻击目标限制、召唤当回合的攻击权限）由服务端 power 脚本控制，写入方未在客户端代码中。

## 代码引用

### EntityBase.cs — `HasRush()`（行：971-974）
```csharp
public bool HasRush()
{
    return this.HasTag(GAME_TAG.RUSH);
}
```
核心 HasTag 调用。EntityBase 提供的标准 tag 查询方法，被游戏逻辑各处调用以判断一个实体是否具有 RUSH 关键词。

### RewindGameSpellController.cs — 关键词列表（行：198-212）
```csharp
GAME_TAG.REBORN,
GAME_TAG.DEATHRATTLE,
GAME_TAG.LIFESTEAL,
GAME_TAG.TRIGGER_VISUAL,
GAME_TAG.POISONOUS,
GAME_TAG.BATTLECRY,
GAME_TAG.SPELLPOWER,
GAME_TAG.RUSH,
GAME_TAG.WINDFURY,
GAME_TAG.ELUSIVE,
GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS,
GAME_TAG.ELITE,
GAME_TAG.STEALTH,
GAME_TAG.CURRENT_SPELLPOWER_BASE,
GAME_TAG.SPELLPOWER_ARCANE,
```
RUSH 在"倒带"（Rewind）法术控制器的关键词列表中。此列表用于遍历一个随从拥有的关键词，倒带法术会重新触发这些关键词的效果。RUSH 与其他 14 个关键词并列在此列表中。

### TRL_Dungeon_Boss_203h.cs — Boss 语音触发（行：203-208）
```csharp
if (entity.HasTag(GAME_TAG.RUSH))
{
    yield return base.PlayAndRemoveRandomLineOnlyOnce(actor, this.m_RushLines);
}
```
Rastakhan's Rumble 地下城 Boss 的脚本：当对手打出具有 RUSH 的卡牌时，Boss 播放特化的 Rush 相关语音。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 868 | 868 张卡牌，值均为 1；365 条 isReferenceTag=1，534 条 isPowerKeywordTag=1 |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_RUSH`，tooltip 排序 46000 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 4 | 佣兵技能修改记录，值=1，全部 isReferenceTag=1 |
| SUBSET_RULE | 11 | 多个子集的过滤规则（含 RUSH 和 非RUSH 两种筛选方向） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|------|---------|
| CHARGE | 197 | 同属"登场可攻击"关键词——CHARGE 可攻击英雄，RUSH 仅可攻击随从 |
| WINDFURY | 189 | 同在一个 RewindGameSpellController 关键词列表中 |

## 值语义

**类型**：布尔（标记）

| 值 | 含义 |
|----|------|
| 0 或缺失 | 无 Rush——随从登场当回合不可立即攻击 |
| 1 | Rush——随从登场当回合可立即攻击敌方随从（不能攻击英雄） |

写入方由服务端 power 脚本控制。dbf CARD_TAG 提供静态配置，实际对局中可由效果赋予/移除（如通过战场光环或法术）。
