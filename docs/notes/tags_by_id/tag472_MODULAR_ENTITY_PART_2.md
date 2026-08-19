# MODULAR_ENTITY_PART_2 (472)

## 机制

模块化实体部件 2——存储合体随从的第二个子部件 entityDef ID。与 MODULAR_ENTITY_PART_1 (471) 配对使用，用于合体随从的卡牌文本构建和收藏排序。

### 模块化合体机制

模块化随从磁化到机械随从后形成合体随从。合体后的实体通过两个 tag 存储子部件：
- MODULAR_ENTITY_PART_1 (471)：第一个子部件的 entityDef ID
- MODULAR_ENTITY_PART_2 (472)：第二个子部件的 entityDef ID

PART_2 的消费逻辑与 PART_1 完全对称——所有读取 PART_1 的代码都在紧接着读取 PART_2。

注意区分以下概念：
- **MODULAR_ENTITY_PART_1/2 (471/472)**：存储 entityDef ID，用于合体后的卡牌文本构建
- **MODULAR (849)**：不同的独立 tag，标记实体具有模块化/磁力关键字能力（注意：ID 是 849，不是 472）

### 消费端（与 PART_1 对称的 5 个使用场景）

1. **ModularEntityCardTextBuilder**：在 `GetPowersText()` 中读取 PART_2 获取第二个子部件的卡牌文本
2. **InvestigateCardTextBuilder**：调查机制的卡牌文本构建器，也使用 PART_2
3. **ZilliaxDeluxe3000CardTextBuilder**：奇利亚斯豪华版 3000 型专用文本构建器
4. **CollectionPageManager**：收藏页面排序——先按 PART_1，再按 PART_2
5. **ZilliaxDeckSideboardTray / ZilliaxSideboardDeck**：奇利亚斯侧板系统
6. **ZombeastEnchantmentCardTextBuilder**：僵尸兽附魔文本构建器

### 值的来源

纯运行时 tag——CARD_TAG 中无记录（0 条）。写入路径与 PART_1 相同：Zilliax 客户端侧显式 SetTag，其他场景推测由服务端设定。

### 生命周期

与 MODULAR_ENTITY_PART_1 完全一致——两个 tag 对称使用，生命周期相同。

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
// Token: 0x04010AA7 RID: 68263
MODULAR_ENTITY_PART_1 = 471,
// Token: 0x04010AA8 RID: 68264
MODULAR_ENTITY_PART_2,
// sequential ID = 472
// Token: 0x04010C19 RID: 68633
// ... (omitted intervening enums) ...
MODULAR = 849,
```

### ModularEntityCardTextBuilder.cs — `GetPowersText()`（行 83-92）
```csharp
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
读取 PART_2 的 entityDef ID，获取第二个子部件的卡牌模板文本并提取效果描述。

### InvestigateCardTextBuilder.cs — 调查机制文本构建（行 67-69, 118-120）
```csharp
if (entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_2))
{
    int tag2 = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2);
    // ... 获取模块卡牌文本 ...
}
```
调查机制的 PART_2 读取——与 PART_1 对称。

### ZilliaxDeluxe3000CardTextBuilder.cs — 奇利亚斯文本构建（行 31, 52）
```csharp
int tag2 = entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2);
```
奇利亚斯豪华版 3000 型读取 PART_2 以生成合体描述文本。

### CollectionPageManager.cs — 收藏排序（行 2886）
```csharp
if (num == 0)
{
    num = a.GetEntityDef().GetTag(GAME_TAG.MODULAR_ENTITY_PART_2)
        .CompareTo(b.GetEntityDef().GetTag(GAME_TAG.MODULAR_ENTITY_PART_2));
}
```
PART_1 相同时，按 PART_2 排序。

### ZilliaxDeckSideboardTray.cs — 奇利亚斯侧板写入（行 259, 368）
```csharp
map[GAME_TAG.MODULAR_ENTITY_PART_2] = customizedCard.ModuleCardId2;
```
玩家自定义奇利亚斯模块时，将第二模块的 CardDbId 写入 PART_2。

### ZilliaxSideboardDeck.cs — 侧板套牌发送（行 132, 390）
```csharp
collectionDeckTray.AddCard(DefLoader.Get().GetEntityDef(
    cardToAddEntityDef.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2), true), ...);
```
侧板套牌发送到游戏时，读取 PART_2 获取第二模块卡牌。

### ZombeastEnchantmentCardTextBuilder.cs — 僵尸兽文本构建（行 15-18）
```csharp
if (entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_1)
    && entity.HasTag(GAME_TAG.MODULAR_ENTITY_PART_2))
{
    EntityDef entityDef2 = DefLoader.Get().GetEntityDef(
        entity.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2), true);
```
僵尸兽附魔文本构建器读取 PART_2 获取第二子部件的 entityDef。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MODULAR_ENTITY_PART_1 | 471 | 模块化部件 1——与 PART_2 配对，存储第一个子部件 ID |
| MODULAR | 849 | 模块化关键字标记——注意：ID 是 849，与 MODULAR_ENTITY_PART_2 (472) 是不同的独立 tag |

## 值语义

**类型**：引用（entityDef ID）

| 值 | 含义 |
|----|------|
| 0 | 无第二部件——未合体或只有一个模块 |
| N | 第二个子部件的 entityDef ID（CardDbId） |

CARD_TAG 中无记录（0 条）——纯运行时 tag。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 磁化合体时 PART_2 的值由谁写入 | 与 PART_1 相同——Zilliax 场景客户端显式 SetTag，其他模块化场景推测服务端处理 | ZilliaxDeckSideboardTray.cs 有客户端写入路径；其他场景推测服务端 power 脚本 |
