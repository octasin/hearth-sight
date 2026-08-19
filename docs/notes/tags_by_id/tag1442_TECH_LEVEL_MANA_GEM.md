> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# TECH_LEVEL_MANA_GEM (1442)

## 机制

这是一个布尔型 tag，标记一场对局是否使用"科技等级法力水晶"外观。当对局的 GameEntity 上设置此 tag 后，随从卡牌的法力水晶图标会替换为科技等级（星级）显示。

客户端代码中，此 tag 在以下场景消费：

1. **Actor 渲染判断**：`Actor.UseTechLevelManaGem()` 检查 GameEntity 是否设置此 tag，同时验证实体是否为随从，决定是否使用科技等级水晶样式。
2. **EntityDef 静态判断**：`EntityDef.UseTechLevelManaGem()` 在静态上下文中做同样判断（无需 Actor 实例），用于非游戏中的预览场景。

此 tag 与 COIN_MANA_GEM (1199) 模式类似——都是设置于 GameEntity 上的布尔标记，通过 HasTag 检查决定法力水晶的视觉类型。

### 值的来源

值推测由服务端根据对局模式设置到 GameEntity 实体上（如酒馆战棋模式启用）。客户端仅读取（HasTag），未发现 SetTag 写入。dbf 中无此 tag 的记录（纯运行时 tag）。

### 生命周期

推测在对局初始化时根据游戏模式设置，对局期间不变。写入方由服务端控制，客户端未暴露。

## 代码引用

### Actor.cs — `UseTechLevelManaGem()`（行：6620）
```csharp
public bool UseTechLevelManaGem(bool checkInPlay = false)
{
    GameEntity gameEntityIfAllowed = this.GetGameEntityIfAllowed();
    if (gameEntityIfAllowed == null || !gameEntityIfAllowed.HasTag(GAME_TAG.TECH_LEVEL_MANA_GEM))
    {
        return false;
    }
    if ((this.m_entity != null && this.m_entity.IsMinion()) || (this.m_entityDef != null && this.m_entityDef.IsMinion()))
    {
        if (this.m_card != null && this.m_entity != null && checkInPlay)
        {
```
Actor 在判断是否使用科技等级水晶时，首先检查 GameEntity 的 TECH_LEVEL_MANA_GEM tag，然后验证实体是否为随从。只有两者都满足时才启用科技等级水晶样式。

### EntityDef.cs — `UseTechLevelManaGem()`（行：45）
```csharp
if (!base.IsMinion() && !base.IsBaconSpell())
{
    return false;
}
GameState gameState = GameState.Get();
GameEntity gameEntity = (gameState != null) ? gameState.GetGameEntity() : null;
return gameEntity != null && gameEntity.HasTag(GAME_TAG.TECH_LEVEL_MANA_GEM);
```
EntityDef 的静态判断版本：除了检查 TECH_LEVEL_MANA_GEM 外，还要求实体是随从或酒馆法术。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TECH_LEVEL | 1440 | 同名系统——TECH_LEVEL 是随从个体的科技等级值，TECH_LEVEL_MANA_GEM 控制水晶是否显示科技等级样式 |
| COIN_MANA_GEM | 1199 | 同为 GameEntity 上的法力水晶样式 tag，使用模式一致（HasTag 检查 GameEntity），在 ManaCrystalType 体系中并列 |
| COIN_MANA_GEM_FOR_CHOICE_CARDS | 1643 | 同为水晶样式 tag，用于选择卡牌场景 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不使用科技等级法力水晶（默认外观） |
| 1 | 使用科技等级法力水晶（随从显示星级替代法力消耗） |
