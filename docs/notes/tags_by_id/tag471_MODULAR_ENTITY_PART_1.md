# MODULAR_ENTITY_PART_1 (471)

## 机制

模块化实体部件 1——存储合体随从的第一个子部件 entityDef ID。与 MODULAR_ENTITY_PART_2 (472) 配对使用，用于合体随从的卡牌文本构建和收藏排序。

### 模块化合体机制

模块化随从磁化到机械随从后形成合体随从。合体后的实体通过两个 tag 存储子部件：
- MODULAR_ENTITY_PART_1 (471)：第一个子部件的 entityDef ID
- MODULAR_ENTITY_PART_2 (472)：第二个子部件的 entityDef ID

注意区分以下概念：
- **MODULAR_ENTITY_PART_1/2 (471/472)**：存储 entityDef ID，用于合体后的卡牌文本构建
- **MODULAR (849)**：不同的独立 tag，标记实体具有模块化/磁力关键字能力（注意：ID 是 849，不是 472）

### 消费端（5 个使用场景）

1. **ModularEntityCardTextBuilder**：在 `GetPowersText()` 中读取两个 PART tag 的 entityDef ID，分别获取卡牌模板文本并提取效果描述，合并后作为合体随从的完整卡牌文本
2. **InvestigateCardTextBuilder**：调查机制的卡牌文本构建器，也使用两个 PART tag 来构建合体后的文案
3. **ZilliaxDeluxe3000CardTextBuilder**：奇利亚斯豪华版 3000 型的专用文本构建器，读取两个 PART tag 获取模块卡牌 ID
4. **CollectionPageManager**：收藏页面中合体随从的排序——在 CardDbId 相同时，按 MODULAR_ENTITY_PART_1 的值排序
5. **ZilliaxDeckSideboardTray / ZilliaxSideboardDeck**：奇利亚斯的侧板套牌系统——通过两个 PART tag 写入和读取自定义模块的 CardDbId
6. **ZombeastEnchantmentCardTextBuilder**：僵尸兽附魔的文本构建器，也使用两个 PART tag

### 值的来源

纯运行时 tag——CARD_TAG 中无记录（0 条）。由以下路径写入：
- ZilliaxDeckSideboardTray：玩家自定义奇利亚斯模块时，将选中的模块 CardDbId 分别写入两个 PART tag
- ZilliaxSideboardDeck：侧板套牌发送到游戏时，将列表中的 CardDbId 写入两个 PART tag
- 其他场景：推测由服务端在磁化合体时设定

### 生命周期

- 磁化前：tag 不存在或为 0
- 磁化合体/选模块后：对应端写入选中的 entityDef ID
- 合体随从在场/手牌中：卡牌文本构建器读取两个 PART tag 生成合并文本
- 收藏页面：用于合体随从的排序

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
// Token: 0x04010AA7 RID: 68263
MODULAR_ENTITY_PART_1 = 471,
// Token: 0x04010AA8 RID: 68264
MODULAR_ENTITY_PART_2,
// Token: 0x04010C19 RID: 68633
// ... (omitted intervening enums) ...
MODULAR = 849,
```

### ModularEntityCardTextBuilder.cs — `GetPowersText()`（行 72-92）
```csharp
power1 = string.Empty;
if (entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_1))
{
    int tag = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_1);
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    if (entityDef != null)
    {
        power1 = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
        power1 = this.GetPowerTextSubstring(power1);
    }
}
power2 = string.Empty;
if (entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_2))
{
    int tag2 = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2);
    EntityDef entityDef2 = DefLoader.Get().GetEntityDef(tag2, true);
    if (entityDef2 != null)
    {
        power2 = CardTextBuilder.GetRawCardTextInHand(entityDef2.GetCardId());
        power2 = this.GetPowerTextSubstring(power2);
    }
}
```
通用模块化实体的卡牌文本构建：读取两个 PART tag 的 entityDef ID，分别获取模板文本并提取效果描述，合并后作为合体随从的完整文本。

### InvestigateCardTextBuilder.cs — 调查机制文本构建（行 55-69, 108-120）
```csharp
// BuildCardTextInHand
if (entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_1))
{
    int tag = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_1);
    // ... 获取模块卡牌文本 ...
}
if (entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_2))
{
    int tag2 = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2);
    // ... 获取模块卡牌文本 ...
}
```
调查（Investigate）机制的卡牌文本构建器同样使用两个 PART tag 构建合体文案。

### ZilliaxDeluxe3000CardTextBuilder.cs — 奇利亚斯文本构建（行 30-31, 51-52）
```csharp
int tag = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_1);
int tag2 = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2);
```
奇利亚斯豪华版 3000 型的专用文本构建器，通过两个 PART tag 获取模块卡牌以生成描述文本。

### CollectionPageManager.cs — 收藏排序（行 2882）
```csharp
num = a.GetEntityDef().GetTag(GAME_TAG.MODULAR_ENTITY_PART_1)
    .CompareTo(b.GetEntityDef().GetTag(GAME_TAG.MODULAR_ENTITY_PART_1));
if (num == 0)
{
    num = a.GetEntityDef().GetTag(GAME_TAG.MODULAR_ENTITY_PART_2)
        .CompareTo(b.GetEntityDef().GetTag(GAME_TAG.MODULAR_ENTITY_PART_2));
}
```
收藏页面中合体随从的排序逻辑：先按 MODULAR_ENTITY_PART_1 排序，相同时再按 MODULAR_ENTITY_PART_2 排序。

### ZilliaxDeckSideboardTray.cs — 奇利亚斯侧板写入（行 258-259, 367-368）
```csharp
map[GAME_TAG.MODULAR_ENTITY_PART_1] = customizedCard.ModuleCardId1;
map[GAME_TAG.MODULAR_ENTITY_PART_2] = customizedCard.ModuleCardId2;
```
玩家自定义奇利亚斯模块时，将选中模块的 CardDbId 写入两个 PART tag。

### ZilliaxSideboardDeck.cs — 侧板套牌发送（行 131-132, 389-390）
```csharp
collectionDeckTray.AddCard(DefLoader.Get().GetEntityDef(
    cardToAddEntityDef.GetTag(GAME_TAG.MODULAR_ENTITY_PART_1), true), ...);
collectionDeckTray.AddCard(DefLoader.Get().GetEntityDef(
    cardToAddEntityDef.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2), true), ...);
```
侧板套牌发送到游戏时，读取两个 PART tag 获取模块卡牌。

### ZombeastEnchantmentCardTextBuilder.cs — 僵尸兽文本构建（行 15-18）
```csharp
if (entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_1)
    && entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_2))
{
    EntityDef entityDef = DefLoader.Get().GetEntityDef(
        entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_1), true);
    EntityDef entityDef2 = DefLoader.Get().GetEntityDef(
        entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2), true);
```
僵尸兽附魔文本构建器也使用两个 PART tag 获取合体子部件。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MODULAR_ENTITY_PART_2 | 472 | 模块化部件 2——与 PART_1 配对，存储第二个子部件 ID |
| MODULAR | 849 | 模块化关键字标记——注意：ID 是 849，与 MODULAR_ENTITY_PART_2 (472) 是不同的独立 tag |

## 值语义

**类型**：引用（entityDef ID）

| 值 | 含义 |
|----|------|
| 0 | 无模块化部件——未合体或未选模块 |
| N | 第一个子部件的 entityDef ID（CardDbId） |

CARD_TAG 中无记录（0 条）——纯运行时 tag。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 磁化合体时 PART_1/2 的值由谁写入 | Zilliax 场景客户端有显式 SetTag；其他模块化随从（如机械磁力）的合体发生在服务端 | ZilliaxDeckSideboardTray.cs 有客户端写入；其他模块化场景推测由服务端 power 脚本在合体时设定 |
