# BACON_BUDDY_3_TIMES (4248)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 1 files, 1 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 标记一个酒馆战棋玩家是否拥有伙伴三连机制。当玩家有此 tag 时，伙伴获取上限从 2 提升到 3——玩家的前两次伙伴获取按常规方式触发，第三次获取后伙伴 widget 照常销毁。

写入方未在客户端代码中——此 tag 由服务端（推测为酒馆战棋英雄技能/任务奖励效果）设置到玩家实体上。

### 值的来源

运行时设置（推测由服务端 power 脚本或英雄效果写入）。客户端仅读取消费。

### 生命周期

对局开始后由服务端设置，对局期间不变。客户端在伙伴 widget 初始化时读取一次，决定有效的伙伴获取上限。

## 代码引用

### HeroBuddyWidgetCoinBased.cs — `Start()`（行 27）

```csharp
Player player = component.GetEntity().IsControlledByOpposingSidePlayer() ? gameState.GetOpposingSidePlayer() : gameState.GetFriendlySidePlayer();
Entity entity = (player != null) ? player.GetHero() : null;
int num = 2;
if (player.HasTag(GAME_TAG.BACON_BUDDY_3_TIMES))
{
    num = 3;
}
int num2 = (entity == null) ? 0 : entity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
if (num2 >= num)
{
    Debug.LogWarning("HeroBuddyWidgetCoinBased - Initialized into a state ready to be destroyed");
    component.Destroy();
}
```

在伙伴 widget 初始化时，先检查玩家是否有 BACON_BUDDY_3_TIMES tag：有则伙伴上限为 3，无则为默认的 2。随后检查玩家已获取的伙伴数（`BACON_PLAYER_NUM_HERO_BUDDIES_GAINED`），若已达上限则直接销毁 widget。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PLAYER_NUM_HERO_BUDDIES_GAINED | 2346 | 同一代码块中被读取，用于比较是否达到上限 |
| BACON_HERO_BUDDY_PROGRESS | 2364 | 同一 HeroBuddyWidget 系统，控制伙伴进度条显示 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 伙伴上限为默认值 2 |
| 1 | 伙伴上限提升至 3（三连机制激活） |
