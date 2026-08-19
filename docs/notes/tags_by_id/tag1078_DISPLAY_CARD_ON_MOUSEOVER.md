# DISPLAY_CARD_ON_MOUSEOVER (1078)

## 机制

鼠标悬停时额外展示关联卡牌。挂载在实体（Entity）上，值为 card ID（引用类型 tag）。

当一张卡牌拥有此 tag 时，鼠标悬停在该卡上会在 tooltip 区域额外渲染一张或多张关联卡牌的完整预览。消费代码分布在 Card、DisplayCardsInToolip、TeammateHandViewer、ZoneHand 等多个文件中。

典型使用场景：
- 巨型随从（Colossal）的附属部件——主卡牌通过此 tag 指向附属卡牌
- 多卡牌组合提示——一张卡展示另一张关联卡的预览
- 特殊效果/法术——展示生成或关联的卡牌

通过脚本查 CARD_TAG.json，共有 83 条记录（对应 52 个 distinct card ID——部分多卡指向同一展示目标），tag value 为各类 card ID（范围约 41206—128061），且每条记录中 isReferenceTag=0（非引用标记），说明值直接作为目标卡牌 ID 使用。

关联的 DISPLAY_ENTITY_ON_MOUSEOVER (4516) 功能类似但语义略有不同——本 tag 显示卡牌（card），另一个显示实体（entity）。

### 值的来源

dbf 静态数据定义（CARD_TAG 83 条记录）。卡牌设计时在 dbf 中指定关联展示的卡牌 ID。

### 生命周期

卡牌初始化时从 dbf 加载，对局中不变。

## 代码引用

### Card.cs — 创建 tooltip 中的卡牌（行：6392-6395）
```csharp
if (this.m_entity.HasTag(GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER))
{
    this.m_cardsInTooltip.AddCardsInTooltip(
        this.m_entity.GetTag(GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER));
}
```
读取 tag 值作为目标 card ID，添加到 tooltip 卡牌展示列表中。

### Card.cs — 刷新 tooltip（行：6468-6474）
```csharp
public void RefreshCardsInTooltip()
{
    this.DestroyCardsInTooltip();
    if (this.m_zone is ZoneHand
        && (this.m_entity.IsHero()
            || this.m_entity.HasTag(GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER)
            || this.m_entity.HasTag(GAME_TAG.DISPLAY_ENTITY_ON_MOUSEOVER)))
    {
        this.CreateCardsInTooltip();
    }
}
```
手牌区中的卡牌：如果是英雄或有 DISPLAY_CARD_ON_MOUSEOVER / DISPLAY_ENTITY_ON_MOUSEOVER tag，重建 tooltip。

### DisplayCardsInToolip.cs — 判断是否有关联卡牌（行：258-262）
```csharp
private bool HasRelatedCards()
{
    Entity entity = this.m_ownerCard.GetEntity();
    return entity != null
        && (entity.HasTag(GAME_TAG.COLOSSAL)
            || entity.HasTag(GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER)
            || entity.HasTag(GAME_TAG.DISPLAY_ENTITY_ON_MOUSEOVER)
            || entity.IsHero());
}
```
DISPLAY_CARD_ON_MOUSEOVER 是"有关联卡牌"的四项判断条件之一。

### TeammateHandViewer.cs — 队友手牌展示位置调整（行：530-533）
```csharp
if (entity.HasTag(GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER)
    || entity.HasTag(GAME_TAG.DISPLAY_ENTITY_ON_MOUSEOVER)
    || entity.HasTag(GAME_TAG.BACON_EVOLUTION_CARD_ID)
    || entity.IsHero())
{
    flag = !flag;
}
```
有关联展示 tag 的卡牌在队友手牌预览中，tooltip 弹出方向反转（防止越界）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DISPLAY_ENTITY_ON_MOUSEOVER | 4516 | 同功能类：鼠标悬停展示实体（entity vs card） |
| COLOSSAL | — | 并列条件：HasRelatedCards 中同时检查，巨型随从也显示附加部件 |
| BACON_EVOLUTION_CARD_ID | — | 并列条件：TeammateHandViewer 中 tooltip 方向判断 |

## 值语义

**类型**：整数（card ID 引用）

| 值 | 含义 |
|----|------|
| card ID | 鼠标悬停时在 tooltip 中展示的目标卡牌。CARD_TAG 记录显示值范围跨越约 40000—128000 |
| 0 或不存在 | 无额外展示 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 83 条 CARD_TAG 记录对应的具体卡牌名称和效果 | 未获取 `--all` 标记的完整列表（仅前 20 条 + distinct values 列表） | distinct values 列表可见是 card ID，需 cross-reference card 数据库才能获得名称 |
| 2 | DISPLAY_CARD 与 DISPLAY_ENTITY 在 tooltip 展示上的具体差异 | 客户端渲染逻辑细节 | 名称区分 card/entity，可能在 tooltip 中的渲染方式或交互行为不同 |
