# SHIFTING_WEAPON (550)

> **数据状态**：`_query_tag_index.py` → 客户端有 GAME_TAG 枚举引用但无 HasTag/GetTag/SetTag 消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

此 tag 是"变形"关键词体系中标记"武器变形"的子类型。与 `SHIFTING` (438) 和 `SHIFTING_MINION` (549) 协同工作——`SHIFTING_WEAPON` 专门标记变形为武器类型的卡牌。

客户端 C# 代码显示：TooltipPanelManager 在渲染关键词提示面板时，检测 `tag == GAME_TAG.SHIFTING_WEAPON`（与 SHIFTING_MINION、SHIFTING_SPELL 等并列），读取 `TRANSFORMED_FROM_CARD` 获取变形前的卡牌 ID，然后在提示面板中展示关键词文本。

值的写入和变形逻辑由服务端控制。与 SHIFTING_MINION 的区别在于变形目标类型（武器 vs 随从），这影响客户端的提示文本选择和卡牌视觉表现。

## 代码引用

### TooltipPanelManager.cs — 关键词提示面板（行：1968）
```csharp
if (tag == GAME_TAG.SHIFTING_MINION || tag == GAME_TAG.SHIFTING_WEAPON || 
    tag == GAME_TAG.SHIFTING_SPELL || tag == GAME_TAG.SHIFTING_TOP || 
    tag == GAME_TAG.SHIFTING)
{
    int tag8 = entityBase.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
    // ...
    this.SetupTooltipPanel(entityDef.GetName(), text10);
```
`SHIFTING_WEAPON` 作为变形系列 tag 之一，共享同一提示面板渲染逻辑。

### GAME_TAG.cs — 枚举定义（行：639）
```csharp
SHIFTING_WEAPON,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHIFTING | 438 | 父类型——通用变形关键词标记 |
| SHIFTING_MINION | 549 | 同级子类型——随从变形 |
| TRANSFORMED_FROM_CARD | 待确认 | 记录变形前卡牌 ID，协同显示提示面板 |

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 1 | 该卡牌具有变形（武器）关键词 |
| 0 | 无变形效果 |
