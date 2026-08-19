# HERO_PASSIVE_ID (3487)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 51 records (CARD_TAG) | `_query_card_tag.py` → 51 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

HERO_PASSIVE_ID 是一个引用型 tag，存储英雄被动技能对应的卡牌 DBID。`GameUtils.GetHeroPassiveCardIdFromHero()` 通过 `GetCardTagValue` 读取此 tag 的值，随后用 `TranslateDbIdToCardId()` 将其解析为实际的被动技能卡牌 ID。

dbf 有 51 条 CARD_TAG 记录，每条记录的值是另一个卡牌的 DBID（不同英雄各自对应自己专属的被动技能卡牌）。值各不相同（51 个唯一值），均非 isReferenceTag。dbf 中未见值 0 的记录。这确认了此 tag 是 ID 引用而非布尔标记。

代码搜索范围限定为 index 返回的 `GameUtils.cs` 文件。此 tag 仅在 `GetHeroPassiveCardIdFromHero()` 中被引用，用于被动技能的卡牌 ID 解析。写入方未在客户端代码中。

### 生命周期

客户端仅读取（`GetCardTagValue`），无 SetTag 调用。生命周期（何时写入被动技能 ID）由服务端控制，客户端未暴露。

## 代码引用

### GameUtils.cs — `GetHeroPassiveCardIdFromHero()`（行：991）
```csharp
int cardTagValue = GameUtils.GetCardTagValue(heroCardId, GAME_TAG.HERO_PASSIVE_ID);
if (cardTagValue == 0)
{
    return string.Empty;
}
return GameUtils.TranslateDbIdToCardId(cardTagValue, false);
```
从英雄卡牌读取 HERO_PASSIVE_ID tag 值，若为 0 返回空，否则将值作为 DBID 翻译为被动技能卡牌 ID。这是典型的 ID 引用模式——tag 值指向另一张卡牌。

## dbf 数据

CARD_TAG 共 51 条记录，51 个唯一值（均为引用型 DBID），无 isReferenceTag。不同英雄各自持有不同的被动技能卡牌引用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_POWER | 27 | 同类 ID 引用——存储英雄技能的卡牌 DBID，解析模式相同 |

## 值语义

**类型**：引用（卡牌 DBID）

| 值 | 含义 |
|----|------|
| 0 | 无被动技能 |
| 非零 DBID | 指向被动技能卡牌的数据库 ID |
