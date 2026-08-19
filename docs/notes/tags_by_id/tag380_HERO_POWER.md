# HERO_POWER (380)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 5 files, 6 call sites
> `_query_dbf_tag.py` → 2960 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 2960 cards
> 🔵 客户端可验证

## 机制

HERO_POWER 存储英雄卡对应的英雄技能（Hero Power）卡牌 DBID。值是一个整数，指向另一张卡牌的数据库 ID——即英雄技能卡。

此 tag 仅存在于**英雄卡**（Hero card）上。游戏内当你打出英雄卡替换英雄后，英雄技能也随之替换——客户端通过读取英雄实体上的 HERO_POWER tag 来确定当前英雄技能是什么。

**值的来源**：来自 dbf 静态配置（CARD_TAG 表）。英雄卡在数据库中直接记录其对应的英雄技能卡 DBID。运行时，`TeammateHeroSelectViewer` 会将 dbf 中的值通过 SetTag 写入英雄实体。

**写入方**：客户端在 TeammateHeroSelectViewer 中通过 `SetTag(GAME_TAG.HERO_POWER, value)` 写入。写入值来自 `EntityDef.GetTag(GAME_TAG.HERO_POWER)`——即 dbf 静态值。客户端代码中未见动态修改此值的路径，推测对局中此值通常不变——写入值来自 dbf 静态配置，写入仅发生在实体初始化阶段。

**读取方**：
- UI 层读取频率最高：`Card.cs` 的 `CreateCardsInTooltip()` 读取 HERO_POWER 值，在鼠标悬停时展示英雄技能卡牌的工具提示
- 英雄→技能映射：`GameUtils.GetHeroPowerCardIdFromHero()` 通过 `GetCardTagValue` 读取，将英雄卡映射到其英雄技能卡 ID
- 排行榜显示：`PlayerLeaderboardPlayerOverlay` 读取该值用于对战中玩家信息面板的英雄技能展示

**HandleTagChange 中的特殊行为**：在 `Entity.HandleTagChange()` 的 790 行 `tag <= HERO_POWER` 分支中，HERO_POWER 恰好等于边界值。它不触发 CONTROLLER 区域的标签逻辑，而是落入 `HERO_POWER_ENTITY` 范围检查后被静默返回（line 956-958）。这表示 HERO_POWER 的 tag 变化不需要在 HandleTagChange 中执行额外处理——子卡关系由其他路径管理（`CreateCardsInTooltip` 等自行读取当前值）。

## 代码引用

### Card.cs — `CreateCardsInTooltip()`（行：6388-6391）
```csharp
if (this.m_entity.HasTag(GAME_TAG.HERO_POWER))
{
    this.m_cardsInTooltip.AddCardsInTooltip(this.m_entity.GetTag(GAME_TAG.HERO_POWER));
}
```
当英雄实体拥有 HERO_POWER tag 时，将其值（英雄技能卡 DBID）添加到鼠标悬停工具提示中，使玩家可以看到当前英雄技能的完整卡牌信息。

### GameUtils.cs — `GetHeroPowerCardIdFromHero(string)`（行：969-974）
```csharp
int cardTagValue = GameUtils.GetCardTagValue(heroCardId, GAME_TAG.HERO_POWER);
if (cardTagValue == 0)
{
    return string.Empty;
}
return GameUtils.TranslateDbIdToCardId(cardTagValue, false);
```
从英雄卡 ID 查询其 HERO_POWER tag 值，将 DBID 转换为卡牌 ID 字符串返回。如果该英雄没有英雄技能（值为 0），返回空字符串。

### GameUtils.cs — `GetHeroPowerCardIdFromHero(int)`（行：978-986）
```csharp
if (GameDbf.Card.GetRecord(heroDbId) == null)
{
    Debug.LogError(string.Format("GameUtils.GetHeroPowerCardIdFromHero() - failed to find record for heroDbId {0}", heroDbId));
    return string.Empty;
}
return GameUtils.TranslateDbIdToCardId(GameUtils.GetCardTagValue(heroDbId, GAME_TAG.HERO_POWER), false);
```
整数重载版本，先验证英雄卡记录存在，再读取 HERO_POWER tag。用于内部（已知 DBID 时的）查询。

### PlayerLeaderboardPlayerOverlay.cs（行：818-820）
```csharp
if (hero.HasTag(GAME_TAG.HERO_POWER))
{
    text = GameUtils.TranslateDbIdToCardId(hero.GetTag(GAME_TAG.HERO_POWER), false);
}
```
对战排行榜界面读取英雄的 HERO_POWER 来获取英雄技能卡 ID，用于展示玩家英雄技能信息。`HasTag` 检查确保英雄确实配有一个英雄技能后再读取。

### TeammateHeroSelectViewer.cs（行：62）
```csharp
entity.SetTag(GAME_TAG.HERO_POWER, fullDef.EntityDef.GetTag(GAME_TAG.HERO_POWER));
```
唯一的写入路径。在双打模式选择队友英雄时，从 EntityDef（dbf 定义）中读取 HERO_POWER 值，写入到新创建的英雄实体上。写入值来自 dbf 静态数据。

### Entity.cs — `HandleTagChange()`（行：790, 899, 944, 956）
```csharp
GAME_TAG tag = (GAME_TAG)change.tag;
if (tag <= GAME_TAG.HERO_POWER)          // line 790: HERO_POWER 落入此分支
{
    if (tag <= GAME_TAG.CONTROLLER)      // line 792: false (380 > 50)
    {
        // ... CONTROLLER 及更低 tag 的处理
    }
    else if (tag <= GAME_TAG.HERO_POWER_ENTITY)  // line 944: true (380 < 1646)
    {
        if (tag == GAME_TAG.DISPLAYED_CREATOR) { ... }  // false
        if (tag == GAME_TAG.CREATOR_DBID) { ... }       // false
        if (tag != GAME_TAG.HERO_POWER_ENTITY)           // line 956: true
        {
            return;  // 静默返回，HERO_POWER 无需特殊处理
        }
    }
}
```
在 HandleTagChange 的嵌套条件中，HERO_POWER 落在 `CONTROLLER < tag <= HERO_POWER_ENTITY` 区间（即第 790 行分支、被 944 行的 HERO_POWER_ENTITY 检查捕获）。代码块中省略了 CONTROLLER 分支和 CONTROLLER 到 HERO_POWER_ENTITY 之间的其他 tag 处理（均为 ATTACHED、ZONE、DIVINE_SHIELD、PARENT_CARD 等不相关 tag）。由于 HERO_POWER 不匹配 DISPLAYED_CREATOR 或 CREATOR_DBID，最终在 line 956-958 静默返回。这意味着 HERO_POWER 标签变化不需要客户端执行子卡附加/分离等特殊操作——英雄技能的视觉更新由读取方（CreateCardsInTooltip 等）主动按需拉取。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_POWER_ENTITY | 1646 | 相邻标签。HandleTagChange 中 HERO_POWER_ENTITY 是同一条件分支的终点标签 |
| ADDITIONAL_HERO_POWER_ENTITY_1 | 4029 | 额外英雄技能标记，可能与英雄卡拥有多个英雄技能相关 |
| DISPLAY_CARD_ON_MOUSEOVER | 1078 | Card.cs 同一方法内读取的另一 tag，类似目的的工具提示展示 |
| DISPLAY_ENTITY_ON_MOUSEOVER | 4516 | Card.cs 同一方法内读取的另一 tag，类似目的的工具提示展示 |

## 值语义

**类型**：引用（整数 DBID，指向另一张卡牌）

| 值 | 含义 |
|----|------|
| 0 | 无英雄技能（`GameUtils.GetHeroPowerCardIdFromHero` 中返回空字符串） |
| N (N > 0) | 英雄技能卡的 DBID，通过 `GameUtils.TranslateDbIdToCardId` 可转换为卡牌 ID 字符串 |

**参考数据**：2960 张英雄卡在 CARD_TAG 中带此 tag，每张英雄卡指向唯一的英雄技能卡 DBID。值分布极广（对应不同的英雄技能卡），常见英雄技能如 40086 出现 3 次、65542 出现 50 次等——推测多张英雄皮肤共用同一个英雄技能。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2960 | 每条记录 cardId 为英雄卡、tagValue 为英雄技能卡 DBID；无 isReferenceTag 标记，均为直值引用 |

HERO_POWER 的值均为 dbf **静态配置**——在数据表中英雄卡直接关联其英雄技能。TeammateHeroSelectViewer 的 SetTag 将 dbf 值复制到实体上，客户端代码中未见其他动态修改路径。
