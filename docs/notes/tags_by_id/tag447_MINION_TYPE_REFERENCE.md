# MINION_TYPE_REFERENCE (447)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT 1)
> `_query_card_tag.py` → 0 cards

## 机制

此 tag 在 KEYWORD_TEXT.json 中有一条记录，键名为 `GLOBAL_KEYWORD_MINION_TYPE_REFERENCE`，说明它是游戏关键词系统的一部分——用于在卡牌文本中标记"随从类型"引用。

从名称推断，此 tag 用于标识一个卡牌/实体与特定随从类型（种族）的关联——可能与 CARDRACE 不同，"REFERENCE"暗示它引用的是另一个实体的随从类型，而非此卡牌自身的种族。但具体引用哪些种族、在什么上下文中使用，客户端代码不可得，写入由服务端控制。

KEYWORD_TEXT 中的 m_noteDesc 为 "Minion Type"，m_tooltipInitOrder 为 70000，说明此关键词在 tooltip 显示中的排序位置较靠后。

### 值的来源

dbf 静态配置——KEYWORD_TEXT.json 中有一条记录将 tag 447 关联到 `GLOBAL_KEYWORD_MINION_TYPE_REFERENCE` 关键词。CARD_TAG.json 中无记录（0 条），说明此 tag 不作为卡牌直接属性存在，仅作为关键词系统的标识符。值的写入方未在客户端代码中。

### 生命周期

关键词文本在游戏启动时从 dbf 加载，对局中不变。客户端通过 TooltipPanelManager 等组件根据此 tag 查找对应关键词文本用于 tooltip 显示。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1287）

```csharp
// Token: 0x04010BF9 RID: 68601
MINION_TYPE_REFERENCE = 447,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | m_ID=24, m_name=GLOBAL_KEYWORD_MINION_TYPE_REFERENCE, m_text=GLOBAL_KEYWORD_MINION_TYPE_REFERENCE_TEXT, m_noteDesc="Minion Type" |

此 tag 不在任何卡牌的 CARD_TAG 中（0 条 CARD_TAG 记录），但出现在 KEYWORD_TEXT.json 中——说明它是一个关键词定义 tag，用于驱动卡牌文本中的关键词显示，而非直接标记卡牌属性。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDRACE | 200 | 从名称推断——CARDRACE 定义卡牌自身的种族，MINION_TYPE_REFERENCE 可能用于引用另一个实体的种族 |

## 值语义

**类型**：布尔（从 KEYWORD_TEXT 记录推断——此 tag 作为关键词标识符，值 1 表示触发该关键词显示）

| 值 | 含义 |
|----|------|
| 0 | 不触发关键词显示（默认） |
| 1 | 触发 MINION_TYPE_REFERENCE 关键词的 tooltip 显示 |
