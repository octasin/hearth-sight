# OUTCAST (1333)

## 机制

流放（Outcast）关键字 tag。标记一张卡牌具有"流放"效果——当该卡牌从手牌的最左侧或最右侧打出时触发额外效果。

流放是恶魔猎手（Demon Hunter）职业的专属关键字。游戏字符串定义：`GLOBAL_KEYWORD_OUTCAST` = "Outcast"，`GLOBAL_KEYWORD_OUTCAST_TEXT` = "A bonus if played as the left- or right-most card in hand."

### 值的来源

CARD_TAG 查询返回 75 张卡牌设置此 tag，值均为 1。来自 dbf 静态配置。

### 生命周期

卡牌设计时固定写入 dbf，对局中不变。流放效果的触发判断由服务端根据手牌位置决定。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，未找到对 GAME_TAG.OUTCAST 的 HasTag/GetTag/SetTag 调用。

### GAME_TAG.cs — 枚举定义（行：659）
```csharp
OUTCAST = 1333,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OUTCAST_KEYWORD | — | 可能存在同系列关键字 tag（未确认 ID） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无流放效果 |
| 1 | 有流放效果——从最左或最右打出时触发额外效果 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 服务端如何判断手牌位置（最左/最右）并决定是否触发流放效果 | 服务端逻辑 | 客户端代码未找到相关判断逻辑 |
| 2 | 是否存在 OUTCAST_KEYWORD 独立 tag 用于 UI 展示 | 需全面搜索 | GAME_TAG.cs 中未找到 OUTCAST_KEYWORD |
