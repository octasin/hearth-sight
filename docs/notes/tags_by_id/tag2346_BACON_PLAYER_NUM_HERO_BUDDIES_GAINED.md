# BACON_PLAYER_NUM_HERO_BUDDIES_GAINED (2346)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 5 files, 11 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_PLAYER_NUM_HERO_BUDDIES_GAINED 是 Battlegrounds 英雄实体上的运行时数值 tag，记录该玩家当前对局中已获得英雄伙伴（Hero Buddy）的次数。取值范围通常为 0（尚未获得）、1（获得第一个伙伴）、2（获得金色版/第二个伙伴），若玩家拥有 `BACON_BUDDY_3_TIMES` 则上线为 3。

该 tag 驱动伙伴 widget 的全套 UI 表现：

- **伙伴卡牌展示**：`BigCard` 在展示伙伴详情时读取此值——若值为 2 则切换为金色版伙伴的卡面
- **widget 阶段切换**：`HeroBuddyWidgetCoinBased` 初始化和 `Entity` 的 tag 变更处理中，值 1 触发进入第二阶段（`EnterStage2()`），值 ≥ 上限则销毁 widget
- **进度条计算**：`HeroBuddyWidgetProgressBar` 使用公式 `100 * numGained + currentProgress` 合成进度条的总进度值（上限 200，即两轮满）
- **VFX 显示控制**：`PlayerLeaderboardPlayerOverlay` 中值为 0 时显示伙伴奖励 VFX（提示尚未获得）

写入方未在客户端代码中——此 tag 由 Battlegrounds 服务端在玩家满足伙伴获得条件时设置。

## 代码引用

### 消费侧——伙伴 UI 展示

#### BigCard.cs — `GetBuddyCardId()`（行：1909-1918）
```csharp
private int GetBuddyCardId(Entity entity, Card card)
{
    int num = entity.GetTag(GAME_TAG.BACON_COMPANION_ID);
    Player player = entity.IsControlledByOpposingSidePlayer() ? GameState.Get().GetOpposingSidePlayer() : GameState.Get().GetFriendlySidePlayer();
    Entity entity2 = (player != null) ? player.GetHero() : null;
    int num2 = (entity2 == null) ? 0 : entity2.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
    if (card.GetZone() is ZoneTeammatePlay)
    {
        num2 = entity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
    }
    if (num2 == 2)
    {
        EntityDef entityDef = DefLoader.Get().GetEntityDef(num, true);
```
伙伴卡牌 ID 查询。读取英雄的 BACON_PLAYER_NUM_HERO_BUDDIES_GAINED——若值为 2 则尝试加载金色版伙伴的 EntityDef。双人模式下额外从当前实体读取（覆盖英雄值）。

#### BigCard.cs — `ShowBattlegroundsHeroBuddy()`（行：2040-2046）
```csharp
Player player = entity.IsControlledByOpposingSidePlayer() ? GameState.Get().GetOpposingSidePlayer() : GameState.Get().GetFriendlySidePlayer();
Entity entity2 = (player != null) ? player.GetHero() : null;
int num2 = (entity2 == null) ? 0 : entity2.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
if (actor.GetCard().GetZone() is ZoneTeammatePlay)
{
    num2 = entity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
}
```
BigCard 中伙伴全屏展示的另一处调用。同样读取英雄的伙伴获得次数，双人模式从当前实体覆盖。随后根据此值决定伙伴卡面的展示版本（金色/普通）。

#### HeroBuddyWidgetCoinBased.cs — `Init()`（行：31-40）
```csharp
int num2 = (entity == null) ? 0 : entity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
if (num2 >= num)
{
    Debug.LogWarning("HeroBuddyWidgetCoinBased - Initialized into a state ready to be destroyed");
    component.Destroy();
}
else if (num2 >= 1)
{
    this.EnterStage2();
}
```
硬币式伙伴 widget 初始化。读取英雄的伙伴获得次数：≥ 上限则销毁 widget（伙伴已全部获得）；≥ 1 则进入第二阶段动画。

#### HeroBuddyWidgetProgressBar.cs — `Init()`（行：25-32）
```csharp
int num = (entity == null) ? 0 : entity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
int num2 = (entity == null) ? 0 : entity.GetTag(GAME_TAG.BACON_HERO_BUDDY_PROGRESS);
int num3 = 100 * num + num2;
if (num3 > 200)
{
    num3 = 200;
}
this.UpdateProgressBar((float)num3 / 200f);
```
进度条式伙伴 widget 初始化。总进度 = 100 * 已获得次数 + 当前轮次进度。上限 200（两轮满），合成比例值后驱动进度条 UI。

#### PlayerLeaderboardPlayerOverlay.cs — VFX 控制（行：594-597）
```csharp
int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
if (gameObject != null)
{
    gameObject.gameObject.SetActive(tag == 0);
}
```
排行榜玩家浮层。当伙伴获得次数为 0 时显示 "BGRewardVFX" 特效，提示玩家尚未获得伙伴奖励。

### 响应侧——tag 变更处理

#### Entity.cs — `HandleTagChange()` 中的区间判定（行：788）
```csharp
GAME_TAG tag = (GAME_TAG)change.tag;
if (tag <= GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
{
```
HandleTagChange 中的早期 return 保护——BACON_PLAYER_NUM_HERO_BUDDIES_GAINED 是该方法处理的 tag 范围上界之一。

#### Entity.cs — OnTagChanged 中的伙伴 widget 激活（行：362, 965）
```csharp
// 行 362：区间判定中的命中检查
if (tag != GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
{
    if (tag != GAME_TAG.BACON_QUEST_COMPLETED)
    {
        return;
    }
    // ... BACON_QUEST_COMPLETED 处理
```
```csharp
// 行 965：伙伴 widget 刷新入口
if (tag != GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
{
    return;
}
Card heroBuddyCard = TB_BaconShop.GetHeroBuddyCard(this.IsControlledByFriendlySidePlayer() ? global::Player.Side.FRIENDLY : global::Player.Side.OPPOSING);
Actor actor3 = (heroBuddyCard != null) ? heroBuddyCard.GetActor() : null;
if (!(actor3 != null) || !actor3.IsShown())
{
    return;
}
```
行 362：在 HandleTagChange 的区间判定链中，BACON_PLAYER_NUM_HERO_BUDDIES_GAINED 是多个 tag 比较节点之一（用于分流不同 tag 的处理逻辑）。

行 965：当此 tag 的实际变更命中时，获取对应的英雄伙伴卡牌 Actor，若已展示则进入后续的 widget 刷新流程。

#### Entity.cs — 伙伴进度条更新（行：1094-1103）
```csharp
global::Player controller = this.GetController();
global::Entity entity8 = (controller != null) ? controller.GetHero() : null;
int num = 0;
if (entity8 != null)
{
    num = entity8.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
}
if (component2 != null)
{
    int num2 = 100 * num + change.newValue;
    if (num2 > 200)
    {
        num2 = 200;
    }
    component2.UpdateProgressBar((float)num2 / 200f);
```
tag 变更时更新伙伴进度条 widget。同样使用公式 `100 * 已获得次数 + 当前进度`，上限 200，驱动 `HeroBuddyWidgetProgressBar`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_COMPANION_ID | 2130 | 伙伴卡牌 dbf ID——与伙伴获得次数共同决定展示哪张卡 |
| BACON_HERO_BUDDY_PROGRESS | 2364 | 当前轮次伙伴进度（0-100）——与 NUM_HERO_BUDDIES_GAINED 合成总进度值 |
| BACON_BUDDY_3_TIMES | 4248 | 拥有此 tag 时伙伴获得次数上限从 2 提升至 3 |
| BACON_BUDDY | 2154 | 标记实体为英雄伙伴 |
| BACON_BUDDY_ENABLED | 2518 | 伙伴系统是否启用 |
| BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD | — | BigCard 展示时的特殊动画模式（出现于同一代码块） |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 尚未获得英雄伙伴 |
| 1 | 已获得第一个伙伴 |
| 2 | 已获得第二个伙伴（通常为金色版） |
| 3 | 已获得第三个伙伴（需 BACON_BUDDY_3_TIMES） |

写入方由 Battlegrounds 服务端在满足条件时设置。dbf 无记录——纯运行时 tag。
