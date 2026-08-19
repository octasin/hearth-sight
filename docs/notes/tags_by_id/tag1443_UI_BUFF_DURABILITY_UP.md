# UI_BUFF_DURABILITY_UP (1443)

## 机制

此 tag 用于在套牌编辑界面（Collection）中显示武器的耐久度增益。当武器在套牌中被 buff（如通过卡牌效果获得耐久度加成），此 tag 存储额外增加的耐久度数值，客户端将其叠加到显示用的 HEALTH 值上。

在 `CollectionDeck` 的牌表构建中，对每个卡槽先检查 `UI_BUFF_ATK_UP`（攻击力增益），再检查此 tag——两者逻辑相同：读取 tag 值，叠加到基础属性的显示值。

此 tag 是纯 UI 用途，仅影响 Collection 界面的展示数值，不影响实际对局中的卡牌属性。

### 值的来源

CARD_TAG 中有 1 条记录（cardId 58173, value 2）。值在 dbf 中预设，或由 Collection 系统根据套牌 buff 计算。

### 生命周期

在 Collection 界面中根据套牌 buff 计算和更新。对局中不使用。

## 代码引用

### CollectionDeck.cs — 套牌 UI 属性计算（行：1914-1918）
```csharp
int tag5 = entityDef.GetTag(GAME_TAG.UI_BUFF_DURABILITY_UP);
if (tag5 != 0)
{
    int tag6 = collectionDeckSlot.m_entityDefOverride.GetTag(GAME_TAG.HEALTH);
    collectionDeckSlot.m_entityDefOverride.SetTag(GAME_TAG.HEALTH, tag6 + tag5);
}
```
若 UI_BUFF_DURABILITY_UP > 0，将其值加到显示用的 HEALTH 属性上。与上方的 UI_BUFF_ATK_UP 逻辑结构完全相同。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| UI_BUFF_ATK_UP | 1444 | 同一方法中相邻代码块——相同逻辑处理攻击力增益 |
| HEALTH | 45 | 此 tag 的值叠加到 HEALTH 的显示值上 |

## 值语义

**类型**：数值（耐久度增益量）

| 值 | 含义 |
|----|------|
| 0 | 无耐久度增益 |
| > 0 | 额外增加的耐久度数值 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | cardId 58173 具体是哪张卡牌 | CARD_TAG 仅返回 cardId 数值 | 需查询 CARD.json 获取名称 |
| 2 | tag 值在 Collection 中由谁计算 | 客户端仅 GetTag 消费 | 设置逻辑可能在服务端或 Collection 系统中 |
