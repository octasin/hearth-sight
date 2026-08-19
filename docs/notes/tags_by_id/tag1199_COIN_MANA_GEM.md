> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 8 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG 2) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

# COIN_MANA_GEM (1199)

## 机制

COIN_MANA_GEM 是一个布尔型 tag，标记一场对局是否使用"硬币法力水晶"（Coin Mana Gem）外观。当对局的 GameEntity 上设置此 tag 后，客户端的法力水晶图标会切换为硬币风格（代替默认的蓝色水晶）。

客户端代码的消费路径如下：
1. **法力水晶视觉更新**：`GameEntity.OnTagChanged()` 监听到 COIN_MANA_GEM tag 变化时，调用 `UpdateManaCrystalManager()`，将法力水晶类型设置为 `ManaCrystalType.COIN`。
2. **Actor 行为**：`Actor.UseCoinManaGem()` 检查 GameEntity 是否设置了此 tag，决定是否使用硬币水晶相关的 UI 行为。
3. **卡牌显示逻辑**：`Card.cs` 中检查此 tag 来决定秘密/任务类卡牌从秘密区域移入坟场时的特殊显示处理。

值的来源推测为 dbf 中 GameEntity 卡牌的定义（2 张卡牌关联此 tag，值均为 1），由服务端在对局初始化时设置到 GameEntity 实体上。客户端代码中仅读取（HasTag），未发现 SetTag 写入调用。

### 值的来源

值来自 dbf 静态数据（CARD_TAG.json，2 条记录），由服务端在对局创建时设置到 GameEntity。客户端仅读取，不写入。

### 生命周期

在对局开始时随 GameEntity 创建而设置，对局期间不变。客户端未发现对该 tag 的写入逻辑。

## 代码引用

### Actor.cs — `UseCoinManaGem()`（行：6644）
```csharp
public bool UseCoinManaGem()
{
    GameEntity gameEntityIfAllowed = this.GetGameEntityIfAllowed();
    return gameEntityIfAllowed != null && gameEntityIfAllowed.HasTag(GAME_TAG.COIN_MANA_GEM);
}
```
Actor 通过检查 GameEntity 的 COIN_MANA_GEM tag 来判断是否启用硬币水晶相关的 UI 行为。

### Card.cs — Zone 切换逻辑（行：7956）
```csharp
else if (this.m_prevZone is ZoneSecret && this.m_zone is ZoneGraveyard && GameState.Get().GetGameEntity().HasTag(GAME_TAG.COIN_MANA_GEM) && this.m_entity.IsSecretLike())
{
    flag = true;
    this.m_actorReady = true;
    this.m_shown = false;
    this.m_actor.Hide();
```
当卡牌从秘密区域移入坟场时，如果 GameEntity 有 COIN_MANA_GEM tag 且该实体是秘密类卡牌，则执行特殊处理（隐藏 Actor 而非正常销毁）。

### GameEntity.cs — `UpdateManaCrystalManager()`（行：563-591）
```csharp
private void UpdateManaCrystalManager(GAME_TAG tag, int value)
{
    ManaCrystalType manaCrystalType = ManaCrystalType.DEFAULT;
    if (value > 0)
    {
        if (tag == GAME_TAG.BACON_ALT_TAVERN_IN_PROGRESS)
        {
            manaCrystalType = ManaCrystalType.CHRONUM;
        }
        else if (tag == GAME_TAG.COIN_MANA_GEM && !base.HasTag(GAME_TAG.BACON_ALT_TAVERN_IN_PROGRESS))
        {
            manaCrystalType = ManaCrystalType.COIN;
        }
    }
    else if (tag == GAME_TAG.BACON_ALT_TAVERN_IN_PROGRESS)
    {
        if (base.HasTag(GAME_TAG.COIN_MANA_GEM))
        {
            manaCrystalType = ManaCrystalType.COIN;
        }
    }
    else if (tag == GAME_TAG.COIN_MANA_GEM && base.HasTag(GAME_TAG.BACON_ALT_TAVERN_IN_PROGRESS))
    {
        manaCrystalType = ManaCrystalType.CHRONUM;
    }
    ManaCrystalMgr.Get().Reset();
    ManaCrystalMgr.Get().SetManaCrystalType(manaCrystalType);
    TurnStartManager.Get().ClearNotifyOfManaCrystal();
}
```
核心方法：根据 COIN_MANA_GEM 和 BACON_ALT_TAVERN_IN_PROGRESS 两个 tag 的状态组合，决定法力水晶的视觉类型。COIN_MANA_GEM 为 true 时设置为 COIN 类型，但若同时有 BACON_ALT_TAVERN_IN_PROGRESS 则为 CHRONUM 类型（酒馆替代酒馆在进程中时优先使用 CHRONUM 水晶）。

### GameEntity.cs — `OnTagsChanged()` / `OnTagChanged()`（行：617, 636, 682, 715）
```csharp
// OnTagsChanged 中（行 617）：
if (name != GAME_TAG.COIN_MANA_GEM)
{
    if (name != GAME_TAG.BOARD_VISUAL_STATE)
    {
        if (name != GAME_TAG.BACON_ALT_TAVERN_IN_PROGRESS)
        {
            continue;
        }
    }
    // ...
}
this.UpdateManaCrystalManager((GAME_TAG)tag.Name, tag.Value);

// OnTagChanged 中（行 682）：
if (tag <= GAME_TAG.COIN_MANA_GEM)
{
    // ... 处理其他 tag ...
    if (tag != GAME_TAG.COIN_MANA_GEM)
    {
        return;
    }
}
// 到达此处后进入 UpdateManaCrystalManager 调用路径
```
`OnTagsChanged` 和 `OnTagChanged` 负责分发 tag 变化事件。当 COIN_MANA_GEM tag 发生变化时，调用 `UpdateManaCrystalManager()` 更新法力水晶显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COIN_MANA_GEM_FOR_CHOICE_CARDS | 1643 | 同类 tag，用于选择卡牌场景的硬币水晶外观 |
| TECH_LEVEL_MANA_GEM | 1442 | 同类 tag，用于科技等级法力水晶外观 |
| BACON_ALT_TAVERN_IN_PROGRESS | 2591 | 与 COIN_MANA_GEM 互斥——同时在 GameEntity.UpdateManaCrystalManager 中判断，决定最终水晶类型为 COIN 还是 CHRONUM |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不使用硬币法力水晶外观（默认蓝色水晶） |
| 1 | 使用硬币法力水晶外观 |

## dbf

CARD_TAG 中有 2 条记录（2 张卡牌/实体定义），值全部为 1。此 tag 仅通过 dbf 静态配置使用，无运行时动态写入。
