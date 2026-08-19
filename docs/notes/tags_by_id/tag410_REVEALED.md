# REVEALED (410)

## 机制

标记实体已被对手知晓——对手客户端可以看见此卡牌的真实名称和卡面，而非通用占位文本。这是一个**信息可见性标记**，驱动客户端 UI 的信息展示级别。

### 信息隐藏与揭示

当一张卡牌在对手视角中 REVEALED=0 时：
- 对手客户端不显示真实卡牌名称（使用占位文本如"对手的卡牌"）
- 卡牌文本中引用此实体时替换为通用描述

当 REVEALED=1 时：
- 对手客户端可以看到卡牌真实名称和卡面
- 卡牌文本中引用此实体时使用真实名称

触发揭示的场景：卡牌被打出进入战场、被弃置展示、被对手效果探查等。

### Card.cs 中的抽牌路径

对手抽牌时，Card.cs 根据 REVEALED 决定动画类型：
- REVEALED=1 → DrawKnownOpponentCard()（对手可见卡牌真身）
- REVEALED=0 → DrawUnknownOpponentCard()（对手只看到卡背）

### MultipleEntityNamesCardTextBuilder.cs 中的名称替换

在构建含多实体名称的卡牌文本时，若实体由对手控制、未被揭示且不在战场上，则用占位文本替换真实名称。

### 值的来源

运行时由服务端根据信息可见性设定。CARD_TAG 中无记录（0 条）。

### 生命周期

- 对局开始：卡牌在 deck 中默认 REVEALED=0
- 卡牌被打出/弃置/探查暴露：服务端 SetTag(REVEALED, 1)
- 卡牌回手/洗入牌库：可能重置为 0

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
REVEALED = 410,
```

### EntityBase.cs — 查询揭示状态
```csharp
public bool IsRevealed()
{
    return this.HasTag(GAME_TAG.REVEALED);
}
```

### Card.cs — 对手抽牌时根据揭示状态选择动画
```csharp
if (this.m_entity.HasTag(GAME_TAG.REVEALED))
{
    base.StartCoroutine(this.DrawKnownOpponentCard(zoneHand, srcDeck));
}
else
{
    base.StartCoroutine(this.DrawUnknownOpponentCard(zoneHand, srcDeck));
}
```

### MultipleEntityNamesCardTextBuilder.cs — 未揭示时隐藏实体名称
```csharp
else if (entity2.IsControlledByOpposingSidePlayer() 
    && !entity2.HasTag(GAME_TAG.REVEALED) 
    && entity2.GetZone() != TAG_ZONE.PLAY)
{
    array[i] = text;  // 使用占位文本
}
else
{
    array[i] = entity2.GetName();  // 使用真实名称
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGE_REVEALED | 2684 | 锻造揭示——卡牌被锻造后的揭示状态变体 |
| PREPARE_REVEALED | 2692 | 预备揭示——准备阶段揭示动画相关 |
| HISTORY_PROXY | 54 | 历史代理——代理实体改写历史记录时的信息可见性配合 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未被揭示——对手不可见真实名称 |
| 1 | 已揭示——对手可看到真实卡牌信息 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | SET 端代码——哪个服务端方法负责 SetTag(REVEALED, 1) | 未搜索服务端/网络层代码 | IsRevealed() / HasTag 为客户端查询端 |
