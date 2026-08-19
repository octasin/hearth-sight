# BACON_FACTION_BANNERS_ENABLED (4383)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 1 files, 1 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 控制酒馆战棋中是否显示佣兵阵营横幅（Faction Banner）。设置在 GameEntity 上，作为全局开关。当游戏模式为酒馆战棋且 GameEntity 未设置此 tag 时，阵营横幅背景和图标被隐藏。

在佣兵模式中，每张卡牌可能属于不同阵营（联盟/部落/等等），阵营横幅显示在卡牌上作为视觉标识。此 tag 允许酒馆战棋模式选择性启用或禁用此视觉效果——默认为禁用（tag 不存在或为 0 时横幅隐藏）。

### 值的来源

推测由服务端根据酒馆战棋对局配置（如特定异常模式）设置到 GameEntity 上。客户端仅读取。

### 生命周期

对局开始时设置，对局期间不变。

## 代码引用

### Actor.cs — `UpdateMercenaryFactionBannerMesh()`（行 3053）

```csharp
private void UpdateMercenaryFactionBannerMesh(EntityBase entityDef, string name)
{
    if (this.m_factionBannerBackground == null || this.m_factionBannerIcons == null || this.m_factionBannerIcons.Count == 0)
    {
        return;
    }
    bool flag = GameMgr.Get().IsBattlegrounds();
    GameEntity gameEntity = (GameState.Get() == null) ? null : GameState.Get().GetGameEntity();
    if (flag && gameEntity != null && !gameEntity.HasTag(GAME_TAG.BACON_FACTION_BANNERS_ENABLED))
    {
        this.m_factionBannerBackground.SetActive(false);
        return;
    }
    TAG_LETTUCE_FACTION tag = entityDef.GetTag<TAG_LETTUCE_FACTION>(GAME_TAG.LETTUCE_FACTION);
    bool flag2 = tag > TAG_LETTUCE_FACTION.NONE;
    int num = 0;
    this.m_factionBannerBackground.SetActive(flag2);
```

在更新佣兵阵营横幅时，先判断：如果在酒馆战棋模式中，且 GameEntity 没有 `BACON_FACTION_BANNERS_ENABLED` tag，直接隐藏横幅背景并 return。只有在此 tag 存在（或非酒馆战棋模式）时才继续检查 `LETTUCE_FACTION` 来决定显示哪个阵营图标。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_FACTION | 2720 | 同一方法中控制具体显示哪个阵营图标 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 无此 tag | 酒馆战棋中隐藏阵营横幅 |
| 1 | 酒馆战棋中允许显示阵营横幅 |
