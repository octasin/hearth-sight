# SHIFTING_MINION (549)

> **数据状态**：`_query_tag_index.py` → 客户端有 GAME_TAG 枚举引用但无 HasTag/GetTag/SetTag 消费代码 | `_query_dbf_tag.py` → 1 条 KEYWORD_TEXT 记录 | `_query_card_tag.py` → 0 条记录

## 机制

此 tag 是"变形"关键词体系中标记"随从变形"的子类型。与 `SHIFTING` (438) 协同工作——`SHIFTING` 是通用变形标记，`SHIFTING_MINION` 专门标记变形为随从类型的卡牌。

客户端 C# 代码显示：TooltipPanelManager 在渲染关键词提示面板时，检测 `tag == GAME_TAG.SHIFTING_MINION`（与 SHIFTING_WEAPON、SHIFTING_SPELL 等并列），读取 `TRANSFORMED_FROM_CARD` 获取变形前的卡牌 ID，然后在提示面板中展示关键词文本。`GLOBAL_KEYWORD_SHIFTING_MINION_TEXT` 是此 tag 在 KEYWORD_TEXT 中的文本键。

## 代码引用

### TooltipPanelManager.cs — 关键词提示面板（行：1968）
```csharp
if (tag == GAME_TAG.SHIFTING_MINION || tag == GAME_TAG.SHIFTING_WEAPON || 
    tag == GAME_TAG.SHIFTING_SPELL || tag == GAME_TAG.SHIFTING_TOP || 
    tag == GAME_TAG.SHIFTING)
{
    int tag8 = entityBase.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
    // ...
    string text10 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
    // ...
    this.SetupTooltipPanel(entityDef.GetName(), text10);
```
客户端通过 `GetKeywordTextKey(tag)` 读取对应关键词文本（本例中为 `GLOBAL_KEYWORD_SHIFTING_MINION_TEXT`），然后渲染提示面板。

### GAME_TAG.cs — 枚举定义（行：637-639）
```csharp
SHIFTING_MINION = 549,
SHIFTING_WEAPON,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHIFTING | 438 | 父类型——通用变形关键词标记 |
| SHIFTING_WEAPON | 550 | 同级子类型——武器变形 |
| TRANSFORMED_FROM_CARD | 待确认 | 记录变形前卡牌 ID，协同显示提示面板 |

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 1 | 该卡牌具有变形（随从）关键词 |
| 0 | 无变形效果 |
