# CARES_ABOUT_IMBUE_CARDS (3692)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 21 records (CARD_TAG.json) | `_query_card_tag.py` → 21 cards
> 🔵 客户端可验证

## 机制

CARES_ABOUT_IMBUE_CARDS 是一个布尔型 tag，标记该实体是否"关注"（care about）灌注（Imbue）类卡牌。在客户端代码中，它用于判断一个随从是否为"中立灌注相邻随从"（Neutral Imbue Adjacent Card）——具体而言，实体的职业必须为中立（CLASS=12）且开启此 tag 才算。

从名称推断，此 tag 可能用于标注那些效果与"灌注"关键词互动的卡牌（如"每当你灌注时触发某效果"），但具体的服务端互动逻辑在客户端代码中不可见。

值的写入方未在客户端代码中——推测由服务端 power 脚本在卡牌被打出或进入对局时设置。

### 值的来源

推测由服务端根据卡牌定义在实体创建时写入。dbf 中有 21 张卡牌在 CARD_TAG 中设置了此 tag，值均为 1（布尔真）。

### 生命周期

客户端仅读取此 tag 做属性判断，不写入。推测对局中值不变——卡牌出厂时就确定了是否关心灌注。

## 代码引用

### EntityBase.cs — `IsNeutralImbueAdjacentCard` 属性（行 1334-1340）

```csharp
public bool IsNeutralImbueAdjacentCard
{
	get
	{
		return this.GetTag(GAME_TAG.CLASS) == 12 && this.GetTag(GAME_TAG.CARES_ABOUT_IMBUE_CARDS) != 0;
	}
}
```

在 EntityBase 的属性 getter 中读取。判断逻辑：职业为中立（CLASS=12）且 CARES_ABOUT_IMBUE_CARDS 非零。此属性用于标识"中立灌注相邻随从"这一特殊实体分类。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CLASS | 199 | 同一表达式中共存——IsNeutralImbueAdjacentCard 同时要求 CLASS=12 和 CARES_ABOUT_IMBUE_CARDS 非零 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不关心灌注（或不适用） |
| 非0 | 该实体关心灌注类卡牌 |

所有 dbf 记录的值均为 1。

## dbf

CARD_TAG.json 中有 21 条记录，值均为 1。全部来自 CARD_TAG，无其他 dbf 来源。21 张卡牌均为中立（CLASS=12），且非 isReferenceTag / 非 isPowerKeywordTag。
