# DEMON_PORTAL_DECK (3808)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

DEMON_PORTAL_DECK 是一个设置在英雄实体上的布尔型 tag，用于标记该英雄使用的是"恶魔传送门"套牌。客户端在 InputManager 中检查此 tag 来判断是否需要显示恶魔传送门相关的特殊 UI（如卡牌描述文本）。

在 InputManager 的恶魔传送门相关方法中，从玩家的英雄实体上查询此 tag——如果英雄有 DEMON_PORTAL_DECK tag，则触发对应的 UI 行为。

值的写入方未在客户端代码中——推测由服务端在对局创建时根据玩家所选套牌类型设置。

### 值的来源

推测由服务端写入英雄实体。dbf 中无记录——值为运行时标记。

### 生命周期

客户端仅读取（HasTag），不写入。推测值在对局中不变——套牌类型在开局时确定。

## 代码引用

### InputManager.cs — 恶魔传送门判断方法（行 5046-5052）

```csharp
Player player = friendly ? GameState.Get().GetFriendlySidePlayer() : GameState.Get().GetOpposingSidePlayer();
if (player == null)
{
	return false;
}
Entity hero = player.GetHero();
return hero != null && hero.HasTag(GAME_TAG.DEMON_PORTAL_DECK);
```

在 InputManager 中，通过获取玩家英雄实体并检查 DEMON_PORTAL_DECK tag 来判断是否使用恶魔传送门套牌。方法接受 friendly 参数区分己方/敌方玩家。获取描述的方法 `GetDemonPortalDescription` 紧随其后。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | 同一代码区域——用于获取英雄实体 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非恶魔传送门套牌 |
| 1 | 恶魔传送门套牌——触发特殊 UI 行为 |

## dbf

无记录。值为运行时由服务端动态标记。
