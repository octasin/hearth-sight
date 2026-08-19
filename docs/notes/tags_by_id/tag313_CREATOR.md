# CREATOR (313)

> **Tier 1** 🔵 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 5 files, 8 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

CREATOR 存储的是**创建当前实体的父实体的 Entity ID**。当一个卡牌效果生成另一个实体（如法术召唤随从、任务奖励、双生法术衍生牌），新实体上会设置 CREATOR tag，指向触发该生成的原始实体。

这个 tag 是炉石"来源追溯"系统的核心：客户端通过 CREATOR 可以回答"这张牌是谁造的？"，从而驱动多种游戏逻辑——卡牌文本中显示创建者名称、判断衍生牌的召唤动画类型（双生法术/微缩/巨化）、决定任务奖励的卡面品质（同步创建者的异画/金卡状态）、以及跳过创建者的"登场替代"动画。

dbf 无任何记录——这是一个纯运行时 tag，所有值由服务端 Power 脚本在实体生成时写入。

### 值的来源

服务端在生成新实体时写入 CREATOR tag，值为父实体的 Entity ID。客户端仅读取（全部为 GetTag 调用，无 SetTag）。

### 生命周期

实体生成时由服务端一次性写入，对局中不再改变。新实体离场时随实体销毁。

## 代码引用

### 读取侧 — 获取创建者实体

### EntityBase.cs — `GetCreatorId()`（行：901-903）
```csharp
public int GetCreatorId()
{
	return this.GetTag(GAME_TAG.CREATOR);
}
```
最基础的访问器——返回 CREATOR 中存储的 Entity ID。同文件内 `GetCreatorDBID()`（行 908）则读取 CREATOR_DBID (1284)，两个 tag 配合使用。

### Card.cs — 判断召唤动画类型（行：4745-4760）
```csharp
else
{
	global::Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
	if (entity != null && entity.HasReplacementsWhenPlayed() && this.m_entity.IsSpell())
	{
		List<int> replacementsWhenPlayed = entity.GetReplacementsWhenPlayed();
		bool flag = false;
		if (replacementsWhenPlayed != null && replacementsWhenPlayed.Contains(GameUtils.TranslateCardIdToDbId(this.m_entity.GetCardId(), false)))
		{
			flag = (GameState.Get().GetGameEntity().GetTag(GAME_TAG.USE_FAST_ACTOR_TRANSITION_ANIMATIONS) > 0);
		}
		result = (flag ? SpellType.TWINSPELL_SUMMON_IN_FAST : SpellType.TWINSPELL_SUMMON_IN);
	}
```
当实体是法术且其创建者有"登场替代"列表时，使用快速召唤动画（双生法术模式）。

### Card.cs — 区分微缩/巨化衍生牌（行：7006-7018）
```csharp
global::Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
bool flag = entity != null && entity.HasReplacementsWhenPlayed() && this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT);
if (entity != null && entity.IsMinion())
{
	if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
	{
		flag = false;
	}
	if (entity.HasTag(GAME_TAG.GIGANTIFY) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
	{
		flag = false;
	}
}
```
通过 CREATOR 找到父实体后，检查其是否拥有微缩/巨化关键词，并与当前衍生牌的来源标记交叉验证——防止微缩随从生成的普通衍生牌错误使用微缩动画。

### Card.cs — 跳过"登场替代"动画（行：7675-7692）
```csharp
global::Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
bool flag7 = entity != null && entity.HasReplacementsWhenPlayed() && this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT);
if (entity != null && entity.IsMinion())
{
	if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
	{
		flag7 = false;
	}
	if (entity.HasTag(GAME_TAG.GIGANTIFY) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_GIGANTIFY))
	{
		flag7 = false;
	}
}
```
第三个 Card.cs 引用点——在 ZoneHand 环境中再次执行相同的微缩/巨化判断，控制卡牌入场过渡动画样式。

### QuestProgressUI.cs — 任务奖励卡面品质（行：382-394）
```csharp
Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CREATOR));
TAG_PREMIUM tag_PREMIUM = (entity2 != null) ? entity2.GetPremiumType() : TAG_PREMIUM.NORMAL;
TAG_PREMIUM tag_PREMIUM2 = entity.GetPremiumType();
tag_PREMIUM2 = (CardPortraitQuality.PremiumGreaterOrEqual(tag_PREMIUM, tag_PREMIUM2) ? tag_PREMIUM : tag_PREMIUM2);
if (tag_PREMIUM2 == TAG_PREMIUM.SIGNATURE && !entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
{
	tag_PREMIUM2 = TAG_PREMIUM.GOLDEN;
}
```
任务进度 UI 中显示奖励卡牌时，通过 CREATOR 获取任务实体的品质等级（金卡/异画），使奖励卡牌以创建者的品质显示。

### QuestProgressUI.cs — 进化奖励卡面品质（行：472-483）
```csharp
Entity entity = this.m_originalQuestActor.GetEntity();
Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CREATOR));
TAG_PREMIUM tag_PREMIUM = (entity2 != null) ? entity2.GetPremiumType() : TAG_PREMIUM.NORMAL;
TAG_PREMIUM premiumType = entity.GetPremiumType();
TAG_PREMIUM tag_PREMIUM2 = CardPortraitQuality.PremiumGreaterOrEqual(tag_PREMIUM, premiumType) ? tag_PREMIUM : premiumType;
```
同一文件中的第二个引用——处理进化/升级后的任务奖励卡牌品质，逻辑与第一个引用点相同。

### ReferenceCreatorEntityCardTextBuilder.cs — 卡牌文本显示创建者名称（行：11-22）
```csharp
public override string BuildCardTextInHand(Entity entity)
{
	string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
	Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CREATOR));
	string text = (entity2 != null && entity2.HasValidDisplayName()) ? entity2.GetName() : GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
	string text2 = TextUtils.TryFormat(rawCardTextInHand, new object[]
	{
		text
	});
	return TextUtils.TransformCardText(entity, text2);
}
```
最直接的 CREATOR 消费场景——卡牌文本构建器读取创建者实体的名称，嵌入到"由 {创建者} 创造"之类的模板文本中。

### ZoneChangeList.cs — 忽略区域变更判断（行：435-439）
```csharp
global::Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CREATOR));
return (entity2 == null || !entity2.HasReplacementsWhenPlayed()) && this.m_ignoreCardZoneChanges;
```
在判断是否忽略卡牌的区域变更时，检查创建者是否有"登场替代"效果——如果创建者有替代效果，则不允许忽略区域变更。

### GAME_TAG.cs — 枚举定义（行：787）
```csharp
CREATOR = 313,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATOR_DBID | 1284 | CREATOR 的 dbf 版本——存储创建者的卡牌 dbf ID，与 CREATOR（Entity ID）互补 |
| DISPLAYED_CREATOR | 385 | 同系统——存储 UI 中显示用的创建者 ID |
| CREATED_AS_ON_PLAY_REPLACEMENT | 3882 | 配合使用——标记当前实体是作为"登场替代"被创建的，Card.cs 中与 CREATOR 联合判断 |
| CREATED_BY_MINIATURIZE | 3433 | 配合使用——标记由微缩效果创建，Card.cs 中与 CREATOR 联合判断以排除动画误判 |
| CREATED_BY_GIGANTIFY | 3434 | 配合使用——标记由巨化效果创建，同微缩模式 |
| CREATED_BY_TWINSPELL | 3432 | 配合使用——标记由双生法术创建，Card.cs 中关联判断 |
| MINIATURIZE | 3318 | 创建者能力——Card.cs 检查创建者是否有微缩关键词以决定动画 |
| GIGANTIFY | 3399 | 创建者能力——Card.cs 检查创建者是否有巨化关键词以决定动画 |
| FAKE_CONTROLLER | 2032 | EntityBase.cs 中相邻使用——GetControllerId() 读取 FAKE_CONTROLLER，与 GetCreatorId() 模式相同 |

## 值语义

**类型**：引用（存储 Entity ID）

| 值 | 含义 |
|----|------|
| 0 | 无创建者（非衍生实体、对局开始即存在的实体） |
| N (>0) | 创建者的 Entity ID——通过 `GameState.Get().GetEntity(N)` 可获取父实体引用 |
