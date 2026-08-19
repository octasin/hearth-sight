# MINIATURIZE (3318)

## 机制

MINIATURIZE 是"微缩"关键字（KEYWORD_TEXT 记录：`m_name: "GLOBAL_KEYWORD_MINIATURIZE"`, `m_text: "GLOBAL_KEYWORD_MINIATURIZE_TEXT"`）。从游戏机制和代码证据推断，具有此关键字的随从牌在打出后，玩家会获得一张微缩复制品。

客户端代码中的消费逻辑有两处：

1. **随从进场动画跳过**（Card.cs）：当一张随从牌进入手牌区域时，检查其 CREATOR（创造者）实体是否具有 MINIATURIZE。如果 CREATOR 有 MINIATURIZE 且当前实体不是由 MINIATURIZE 创建的（即 `!CREATED_BY_MINIATURIZE`），则跳过"打出替换"标记（`flag = false`）。这意味着：原版随从打出时产生微缩复制品，复制品的 CREATOR 是原版随从。当复制品进入手牌时，因为其 CREATOR 有 MINIATURIZE 且自身不是 MINIATURIZE 创建的，所以跳过替换动画。类似逻辑也用于 GIGANTIFY。

2. **手牌法术待处理状态**（TwinspellHoldSpell.cs）：`GetCorrectHoldSpell` 方法检查原始法术实体是否具有 MINIATURIZE tag，如果是则返回 `SpellType.MINIATURIZE_PENDING`，用于在手牌中显示待处理的微缩法术视觉效果。MINIATURIZE 在这里复用了 Twinspell 的手牌待处理机制。

值的来源：CARD_TAG.json 中有 19 条记录（均为 `tagValue: 1`），KEYWORD_TEXT.json 中有 1 条本地化记录。此 tag 在 dbf 中定义为关键字属性。微缩复制品的具体生成逻辑（1/1 身材等属性）由服务端 power 脚本负责，客户端代码中未见生成逻辑。

### 生命周期

tag 值在 dbf 中静态定义，推测在卡牌初始化时设置，对局过程中不变。客户端仅在判断动画和视觉效果时读取，不修改此 tag。

## 代码引用

### Card.cs — `Process_OldActorIsNull_WarpStuff()`（行：7010）
```csharp
global::Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
bool flag = entity != null && entity.HasReplacementsWhenPlayed() && this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT);
if (entity != null && entity.IsMinion())
{
	if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
	{
		flag = false;
	}
```
当随从进入手牌区域（warp）时，如果其创造者具有 MINIATURIZE 且当前实体不是微缩创建的，则取消替换标记——微缩复制品本身不触发额外的替换动画。

### Card.cs — `OnActorChanged()`（行：7679）
```csharp
global::Entity entity = GameState.Get().GetEntity(this.m_entity.GetTag(GAME_TAG.CREATOR));
bool flag7 = entity != null && entity.HasReplacementsWhenPlayed() && this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT);
if (entity != null && entity.IsMinion())
{
	if (entity.HasTag(GAME_TAG.MINIATURIZE) && !this.m_entity.HasTag(GAME_TAG.CREATED_BY_MINIATURIZE))
	{
		flag7 = false;
	}
```
与 `Process_OldActorIsNull_WarpStuff` 中相同逻辑的第二处出现，在 Actor 切换场景中同样阻止微缩复制触发替换动画。

### TwinspellHoldSpell.cs — `GetCorrectHoldSpell()`（行：52）
```csharp
if (this.m_originalSpellEntity.HasTag(GAME_TAG.MINIATURIZE))
{
	result = SpellType.MINIATURIZE_PENDING;
}
else if (this.m_originalSpellEntity.HasTag(GAME_TAG.GIGANTIFY))
{
	result = SpellType.GIGANTIFY_PENDING;
}
```
手牌中的法术检查原始法术实体是否具有 MINIATURIZE，如果有则返回 MINIATURIZE_PENDING 法术类型。MINIATURIZE 的待处理视觉效果复用了 Twinspell 的手牌机制。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CREATED_BY_MINIATURIZE | — | 标记实体是由微缩效果创建的复制品 |
| GIGANTIFY | — | 同类型的关键字（巨化），代码中与 MINIATURIZE 并列处理 |
| MINI | — | TwinspellHoldSpell.cs 中也检查 childCard 的 MINI tag（第37行），与 MINIATURIZE 的手牌视觉效果有关联 |
| CREATOR | — | MINIATURIZE 的检查总是针对 CREATOR 实体，而非当前实体 |

注意：CREATED_BY_MINIATURIZE、GIGANTIFY、MINI、CREATOR 的 tag ID 未在本文档中确定——需查阅 GAME_TAG.cs 或其他数据源获取。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 卡牌具有微缩关键字 |
| 0 | 无微缩关键字 |
