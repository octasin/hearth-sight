# SHATTER (4239)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site | 🔵 客户端可验证
> `_query_dbf_tag.py` → 8 records (CARD_TAG.json 7 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 7 cards

## 机制

SHATTER 是一个关键词 tag，标记卡牌拥有"破碎"（Shatter）关键词。拥有此关键词的卡牌从手牌打出后，其效果触发，随后该卡牌被移出对局（"破碎"）。这与 FORGE（锻造）关键词的"打出→效果→消失"模式类似。

客户端代码中，直接消费点仅有一处：`EntityBase.IsShatterable()` 通过 `HasTag(GAME_TAG.SHATTER)` 判断实体是否可破碎。该方法的返回值被 `Entity.IsHiddenShatter()` 组合使用，后者是破碎关键词视觉展示的核心分支条件——当卡牌拥有 SHATTER（或已破碎 SHATTERED）、处于隐藏状态、由被遮蔽玩家控制时，触发一整套专用 UI 展示逻辑。

破碎的视觉展示涉及 6 个文件：ActorNames（历史预制体）、Actor（费用文字/描述文字/状态标记）、HistoryManager（牌背纹理）、HistoryInfo（可显示实体验证）、PlaySpellCardFromDeckSepll（施法动画）。这些文件均通过 `IsHiddenShatter()` 间接消费 SHATTER tag。

服务端负责实际的破碎逻辑处理（打出卡牌→触发效果→设为 SHATTERED→移出游戏），客户端仅读取此 tag 用于 UI 展示判断。写入方推测为服务端，客户端代码中无 SetTag 路径。

### 值的来源

SHATTER tag 的值来自 dbf 静态配置（CARD_TAG.json）。7 张记录的 tagValue 均为 1（布尔型），表示该卡牌天生拥有破碎关键词。SHATTERED（4240）则是运行时由服务端设置的 tag，在破碎效果触发后标记。

### 生命周期

SHATTER tag 在卡牌创建时从 dbf 加载，对局中不变——它表示该卡牌"拥有破碎关键词"这一静态属性。破碎实际触发后，推断服务端将打出的卡牌标记为 SHATTERED（4240），随即将其移出游戏。这两个 tag 的语义区别：SHATTER 表示"有破碎能力"，SHATTERED 表示"已破碎"。

## 代码引用

### EntityBase.cs — `IsShatterable()`（行：1234）

```csharp
// Token: 0x060130D0 RID: 78032 RVA: 0x0011B630 File Offset: 0x00119830
public bool IsShatterable()
{
	return this.HasTag(GAME_TAG.SHATTER);
}
```

客户端唯一的直接 HasTag 调用点。通过检查实体是否携带 SHATTER tag 来判断该卡牌是否可破碎。返回值被 `IsHiddenShatter()` 消费。

### Entity.cs — `IsHiddenShatter()`（行：3869）

```csharp
// Token: 0x0601301E RID: 77854 RVA: 0x0011AC9F File Offset: 0x00118E9F
public bool IsHiddenShatter()
{
	return (base.IsShatterable() || base.HasTag(GAME_TAG.SHATTERED)) && this.IsHidden() && this.IsControlledByConcealedPlayer();
}
```

组合判断方法。卡牌满足全部三个条件时视为"隐藏破碎"：(1) 拥有破碎关键词（SHATTER）或已破碎（SHATTERED），(2) 卡牌处于隐藏状态，(3) 由被遮蔽的玩家控制。此方法是以下所有 UI 层代码调用 SHATTER 相关逻辑的入口。

### ActorNames.cs — 获取历史记录预制体（行：554）

```csharp
if (entity.IsHiddenShatter() && !isChild)
{
	return ActorNames.GetHistoryShatterActor();
}
```

```csharp
// Token: 0x060063AF RID: 25519 RVA: 0x002E7EB7 File Offset: 0x002E60B7
public static string GetHistoryShatterActor()
{
	return "History_Shattered.prefab:89a0392aa1411f647b3c8a28eb25704c";
}
```

在历史记录磁贴中，隐藏破碎卡牌使用专属预制体 `History_Shattered.prefab` 替代默认隐藏卡牌外观。

### Actor.cs — 费用文字（行：3639）

```csharp
if (this.m_entity.IsHiddenForge())
{
	this.UpdateNumberText(this.m_costTextMesh, "2");
	return;
}
if (this.m_entity.IsHiddenShatter())
{
	this.UpdateNumberText(this.m_costTextMesh, "", true, true);
	return;
}
```

隐藏破碎卡牌在对手视角的费用位置不显示数字，与隐藏锻造卡牌（显示"2"）的行为不同。

### Actor.cs — 描述文字（行：3895）

```csharp
else if (this.m_entity.IsHiddenForge())
{
	text = GameStrings.Get("GAMEPLAY_FORGE_DESC");
}
else if (this.m_entity.IsHiddenShatter())
{
	text = GameStrings.Get("GAMEPLAY_SHATTER_DESC");
}
```

隐藏破碎卡牌显示专门的提示文字 `GAMEPLAY_SHATTER_DESC`，替代普通卡牌描述。

### Actor.cs — 隐藏状态标记（行：4021）

```csharp
bool flag4 = false;
if (this.m_entity != null)
{
	if (this.m_entityDef == null)
	{
		flag = this.m_entity.IsHiddenSecret();
		flag2 = this.m_entity.IsHiddenForge();
		flag3 = this.m_entity.IsHiddenShatter();
		flag4 = this.m_entity.IsHiddenPrepare();
	}
	text = this.m_entity.GetName();
}
```

在 Actor 更新显示名称时，同时标记实体是否处于各种隐藏关键词状态（秘密/锻造/破碎/准备），影响后续名称和外观渲染。

### HistoryManager.cs — 历史记录纹理（行：1399）

```csharp
else if (entity.IsHiddenForge())
{
	result = this.m_forgeCardsTexture;
}
else if (entity.IsHiddenShatter())
{
	result = this.m_shatterCardsTexture;
}
```

历史记录面板中，隐藏破碎卡牌使用专属的破碎纹理 `m_shatterCardsTexture`。

### HistoryInfo.cs — 可显示实体判定（行：37）

```csharp
return infoType - HistoryInfoType.FATIGUE <= 1 || (this.GetDuplicatedEntity() != null
  && (!this.GetDuplicatedEntity().IsHidden()
  || this.GetDuplicatedEntity().IsHiddenSecret()
  || this.GetDuplicatedEntity().IsHiddenForge()
  || this.GetDuplicatedEntity().IsHiddenShatter()
  || this.GetDuplicatedEntity().IsHiddenPrepare()));
```

隐藏破碎卡牌被视为"有有效显示实体"——即使卡牌对对手隐藏，仍需在历史记录中展示其外观。

### PlaySpellCardFromDeckSepll.cs — 施法动画 Actor（行：137）

```csharp
else if (entity.IsHiddenForge())
{
	input = ActorNames.GetHistoryForgeActor();
}
else if (entity.IsHiddenShatter())
{
	input = ActorNames.GetHistoryShatterActor();
}
```

当隐藏破碎卡牌从牌库被施放时，使用破碎专用历史 Actor 播放施法动画。

### GAME_TAG.cs — 枚举定义（行：2223）

```csharp
SHATTER = 4239,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHATTERED | 4240 | 破碎触发后的状态标记，与 SHATTER 在 `IsHiddenShatter()` 中并列检查 |
| FORGE | 3889 | 同模式关键词——`IsForgeable()` / `IsHiddenForge()` 与 SHATTER 的处理管道完全一致 |
| PREPARE | 4354 | 同模式关键词——`IsPrepareable()` / `IsHiddenPrepare()` 与 SHATTER 的处理管道完全一致 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 卡牌没有破碎关键词 |
| 1 | 卡牌拥有破碎关键词——可从手牌打出并破碎以触发效果 |

CARD_TAG 中全部 7 条记录均为 tagValue=1，不存在值为 0 的记录（值为 0 的卡牌不需要显式记录）。

## dbf

| 来源 | 记录数 | 说明 |
|------|--------|------|
| CARD_TAG.json | 7 | 7 张卡牌标记为拥有破碎关键词（值均为 1），其中 2 条 isReferenceTag=1 |
| KEYWORD_TEXT.json | 1 | 关键词本地化文本（m_ID=371，GLOBAL_KEYWORD_SHATTER / GLOBAL_KEYWORD_SHATTER_TEXT），m_tooltipInitOrder=9800 |
