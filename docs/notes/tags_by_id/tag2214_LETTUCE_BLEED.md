# LETTUCE_BLEED (2214)

## 机制

佣兵战纪（Mercenaries）模式中的流血 keyword tag。游戏内 keyword 文本（`GLOBAL_KEYWORD_BLEED_TEXT`，enUS）："Bleeding characters take damage at the end of each turn. Bleeding can be removed by restoring Health." ——流血角色在每回合结束时受到伤害，恢复生命值可移除流血效果。

"LETTUCE" 是炉石内部对佣兵战纪（Mercenaries）模式的代号——该模式下全部 tag 均以 `LETTUCE_` 为前缀（如 `LETTUCE_ROLE`、`LETTUCE_MERCENARY`、`LETTUCE_KEYWORD_ATTACK` 等）。

在 `KEYWORD_TEXT.json` 中，m_tagId=2214 对应 m_ID=223 的 keyword 条目（`GLOBAL_KEYWORD_BLEED`），说明这是一个面向玩家的正式游戏关键词（而非仅内部实现用的 tag）。

### 值的来源

`CARD_TAG.json`（dbf 中 `CARD_TAG` asset 的完整导出，含全部卡牌的 tag 静态配置）中有 102 条 tagId=2214 的记录。所有记录 `m_tagValue` 均为 1，`m_isPowerKeywordTag` 均为 0。其中 101 条 `m_isReferenceTag=1`（引用型——表示该卡牌引用/涉及流血 keyword），仅一条 `m_isReferenceTag=0`：

| cardId | noteMiniGuid | 名称 | m_isReferenceTag |
|--------|-------------|------|------------------|
| 87861 | LETL_000_05 | Bleed | 1 |
| 87862 | LETL_000_05e | Bleeding | **0** |

`Bleed`（87861）是施加流血的技能卡，其文本为 "Apply **Bleed (@)** to an enemy."。`Bleeding`（87862）是流血附魔效果卡，其文本为 "This takes @ damage at the end of each turn."，`m_isReferenceTag=0` 说明它是流血效果本身（被引用的目标）而非引用方。

其余 100 张卡牌（如 Serrated Blade、Cleaving Strike、Rending Cleave、Handmaiden's Poison 等）都是引用流血 keyword 的技能或随从，卡牌 ID 的 `noteMiniGuid` 均以 LETL/LT 开头（佣兵战纪专属）。

对局中流血状态由技能动态施加（如 Bleed 卡），客户端 C# 中无 GetTag/SetTag 调用，具体的施加和结算逻辑在服务端。

### 生命周期

**dbf 静态层面**：卡牌在 `CARD_TAG.json` 中静态携带 `m_tagId=2214, m_tagValue=1` 即被打标为"流血相关"。此值不随对局变化。

**对局动态层面**：流血效果由佣兵技能在对局中施加给目标角色（如 Bleed 卡施加 Bleeding 效果）。keyword 文本明确："Bleeding can be removed by restoring Health."——恢复生命值可移除流血。流血的伤害触发时机为每回合结束（"at the end of each turn"），伤害量为参数化值（卡牌文本中用 `@` 占位，如 "takes @ damage"）。施加、伤害计算、移除均由服务端控制，客户端仅展示状态。

## 代码引用

**搜索范围声明**：在 `Assembly-CSharp/` 的 4093 个 .cs 文件中，以 `LETTUCE_BLEED`（tag 名）和 `= 2214`（tag ID）为关键词全文搜索。除 `GAME_TAG.cs` 中的枚举定义外，客户端未找到 `HasTag` / `GetTag` / `SetTag` 调用。同时以字符串 `"2214"` 搜索未发现间接引用。

### GAME_TAG.cs — 枚举定义（行：849）

```csharp
// Token: 0x04010B1D RID: 68381
DEATHBLOW = 2185,
// Token: 0x04010B1E RID: 68382
LETTUCE_BLEED = 2214,
// Token: 0x04010B1F RID: 68383
LETTUCE_KEYWORD_CRITICAL_DAMAGE = 2219,
```

客户端唯一引用。`LETTUCE_BLEED` 仅作为枚举值声明，无消费代码。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| `LETTUCE_KEYWORD_CRITICAL_DAMAGE` | 2219 | 同属 LETTUCE keyword 系列，enum 中相邻 |
| `LETTUCE_KEYWORD_ATTACK` | 2159 | 同属 LETTUCE 系列 tag |
| `LETTUCE_KEYWORD_SPELL_COMBO` | 2161 | 同属 LETTUCE 系列 tag |
| `LETTUCE_KEYWORD_ROOT` | 2220 | 同属 LETTUCE keyword 系列 |
| `LETTUCE_KEYWORD_HEALING_POWER` | 2434 | 同属 LETTUCE keyword 系列 |
| `LETTUCE_KEYWORD_SILENCE` | 2631 | 同属 LETTUCE keyword 系列 |

以上均为 `GAME_TAG.cs` 中以 `LETTUCE_` + `KEYWORD_` 前缀命名的 tag，同属佣兵战纪模式关键词系列。客户端 C# 中同样无这些 tag 的消费代码。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 卡牌涉及流血 keyword（CARD_TAG.json 中全部 102 条记录均为该值） |

dbf 中 `m_isReferenceTag=1` 表示该卡引用此 keyword（如技能施加流血）；`m_isReferenceTag=0`（仅 cardId 87862 "Bleeding"）表示该卡是流血效果附魔本身。

对局中对单个角色的实际流血状态（是否流血、伤害量多少）由服务端维护，不通过此 tag 在客户端表达。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 流血效果的伤害量数值（具体的每回合伤害值） | 服务端逻辑；卡牌文本中为 `@` 参数化占位 | 不同技能可能施加不同伤害量的流血（Bleed 卡文本中有 `@` 占位，Serrated Blade 等卡升级后伤害量不同） |
| 2 | 流血效果是否会自动过期（抑或只通过恢复生命值移除） | keyword 文本仅提及"恢复生命值可移除"，未提及时限 | keyword 文本："Bleeding can be removed by restoring Health" |
| 3 | 对局中流血的施加/结算/移除的完整逻辑 | 服务端逻辑；客户端无 GetTag/SetTag 调用 | 施加方式已知（如 Bleed 技能），触发时机已知（回合结束），移除条件已知（恢复生命值） |
| 4 | 是否有 UI / 视觉特效表现流血状态 | 客户端无此 tag 的 GetTag/HasTag 调用；UI 系统可能通过其他渠道（如附魔 entity tag 直接读取）获取流血状态 | 佣兵战纪有独立的 buff/debuff 展示系统 |
| 5 | 流血 tag 与受治疗量 tag（如 LETTUCE_KEYWORD_HEALING_POWER）在代码层面的交互 | 客户端无相关代码；可能完全在服务端结算 | keyword 文本中"恢复生命移除流血"暗示两者存在交互 |
