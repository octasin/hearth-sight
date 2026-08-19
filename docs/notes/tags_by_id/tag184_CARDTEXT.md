# CARDTEXT (184)

## 机制

从名称推断：此 tag 曾用于关联卡牌描述文本。原始设计意图可能是存储一个整数 key，指向本地化系统中的文本条目，用于不同语言环境下展示卡牌描述文字。

在实际项目中，卡牌描述文本的渲染已由 card_text_renderer 系统处理——直接解析 dbf 中 `m_textInHand` 字段的模板文本（含 `$1`/`$2` 占位符、`<b>` 标签、引用链等）。CARDTEXT tag 不参与此流程。

当前客户端 C# 代码中仅 GAME_TAG.cs 保留枚举定义，无任何 HasTag/GetTag/SetTag 调用。CARD_TAG.json 中无任何卡牌记录设置此 tag。以下机制描述均为基于 tag 名称的历史用途推断——当前版本无此 tag 的运行时使用痕迹。

### 值的来源

CARD_TAG.json 中无记录。如果此 tag 曾在早期版本使用，值应来自 dbf 静态表，但当前版本已无数据。

### 生命周期

无法从客户端代码确定。如果仍在服务端使用，生命周期由服务端控制。如果已废弃，则无运行时行为。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag/GetTag/SetTag 调用。

### GAME_TAG.cs — enum 定义（行：433）

```csharp
// Token: 0x04010A4D RID: 68173
COLLECTIBLE = 321,
// Token: 0x04010A4E RID: 68174
CARDTEXT = 184,
// Token: 0x04010A4F RID: 68175
CUSTOMTEXT1 = 1093,
```

仅 enum 定义。注意：客户端代码中存在 `OVERRIDECARDTEXTBUILDER` (782) 等 tag——这些是不同的 tag，与 CARDTEXT (184) 无关。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CUSTOMTEXT1 | 1093 | enum 定义中与 CARDTEXT 相邻，名称语义相似（自定义文本引用） |
| OVERRIDECARDTEXTBUILDER | 782 | 名称含 CARDTEXT，但属于 card_text_renderer 系统——覆盖卡牌文本构建器类型。与 CARDTEXT (184) 功能可能无关 |

CARDTEXT_ENTITY 系列 (2655-2664) 和 CARDTEXT_ENTITY_AS_NUMBERS (2802) 名称含 CARDTEXT，但从名称空间推断它们属于多实体卡牌文本系统，与本 tag (184) 的关系无法从客户端代码确认。

## 值语义

**类型**：未确认（客户端无法判定）

| 值 | 含义 |
|----|------|
| 未确认 | 当前无卡牌设置此 tag，历史使用模式不可考 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 此 tag 是否已被完全废弃——如果不是，当前版本的具体用途 | 客户端无消费代码，CARD_TAG 无记录 | enum 名称无 _DEPRECATED 后缀 |
| 2 | 值与 Strings/ 本地化系统的具体映射关系 | 客户端逻辑已由 card_text_renderer 替代 | 名称含 "CARDTEXT" |
| 3 | 与 CARDTEXT_ENTITY 系列 (2655-2664) 的关系 | 客户端无调用链可追溯 | 名称前缀相同但 ID 差距大（184 vs 2655+） |
