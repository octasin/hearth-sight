# BACON_TRIPLE_UPGRADE_MINION_ID (1429)

## 机制

此 tag 存储战棋随从的"三连升级"（triple/golden）版本卡牌 ID。设置在随从的 EntityDef 上，值为对应的金色版卡牌的 dbf 数据库 ID。

当玩家收集到三张相同随从后，它们会合并为一张金色版（triple upgrade）。此 tag 建立了基础版与金色版之间的映射——值指向金色版的卡牌 ID，客户端通过此映射查找和显示金色版随从。

三个消费场景：
1. **BattlegroundsGuidePuck**：显示随从信息悬浮卡时，读取此 tag 获取金色版 EntityDef，创建金色版 hovering actor 供预览。
2. **BattlegroundsMinionGalleryManager**：画廊模式展示随从池时，先检查 `HasTag` 确认该随从有金色版本，再通过 `GetTag` 获取金色版 EntityDef 展示。
3. **BigCard**：查看大卡详情时，若 `GetTag` 值 > 0（表示存在金色版），将显示的卡牌 ID 替换为金色版 ID。

### 值的来源

来自 dbf 静态表（CARD_TAG），预设在战棋随从的卡牌定义中。共 1156 条记录，所有值为卡牌 ID（引用其他卡牌）。是静态引用，对局中不变。

### 生命周期

卡牌定义中预设（dbf）。实体加载时即生效。对局中不变。

## 代码引用

### BattlegroundsGuidePuck.cs — 创建悬浮预览（行：185-195）
```csharp
EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
this.CreateHoverActor(ref this.m_hoverCardActor, entityDef, new Vector3(2.96f, 7f, 0.9f), TAG_PREMIUM.NORMAL);
int tag2 = entityDef.GetTag(GAME_TAG.BACON_TRIPLE_UPGRADE_MINION_ID);
EntityDef entityDef2 = DefLoader.Get().GetEntityDef(tag2, true);
if (entityDef2 == null)
{
    return;
}
```
读取随从的升级 ID，获取金色版 EntityDef 创建预览 hover actor。

### BattlegroundsMinionGalleryManager.cs — 画廊展示（行：1044-1053）
```csharp
if (!entityDef.HasTag(GAME_TAG.BACON_TRIPLE_UPGRADE_MINION_ID))
{
    return;
}
int tag = entityDef.GetTag(GAME_TAG.BACON_TRIPLE_UPGRADE_MINION_ID);
EntityDef entityDef2 = DefLoader.Get().GetEntityDef(tag, true);
if (entityDef2 == null)
{
    return;
}
```
先 HasTag 检查随从是否有金色版本，再用 GetTag 获取金色版 EntityDef。

### BigCard.cs — 大卡详情（行：1924-1928）
```csharp
int tag = entityDef.GetTag(GAME_TAG.BACON_TRIPLE_UPGRADE_MINION_ID);
if (tag > 0)
{
    num = tag;
}
```
查看大卡详情时，若存在金色版（tag > 0），将显示的卡牌 ID 替换为金色版 ID。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TECH_LEVEL | 1440 | 画廊模式中同方法使用——按酒馆等级筛选随从池 |

## 值语义

**类型**：引用（卡牌 dbf ID）

| 值 | 含义 |
|----|------|
| 0 或未设置 | 此随从没有三连升级版 |
| > 0 | 值为对应金色版卡牌的 dbf 数据库 ID |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 1156 条记录中是否每条都唯一对应一个金色版 | CARD_TAG 返回大量 distinct 值，均为 card ID | 需要交叉验证这些 card ID 是否确为金色版随从 |
