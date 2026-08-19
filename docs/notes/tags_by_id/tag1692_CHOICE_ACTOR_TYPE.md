# CHOICE_ACTOR_TYPE (1692)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 3 records (CARD_TAG.json) | `_query_card_tag.py` → 3 cards
> 🔵 客户端可验证（GetTag, HasTag）

## 机制

此 tag 控制"选择卡牌"（Choice Card）界面中，选项卡牌的 **Actor 类型**（即卡牌在界面上的视觉呈现方式）。它是一个枚举值，驱动 `ChoiceCardMgr.LoadChoiceCard()` 中的 Actor 选择逻辑。

在 `ChoiceCardMgr.LoadChoiceCard()` 中（非商店选择的分支），系统检查选项的来源实体（source——发起 Choice Card 效果的实体）是否带有此 tag。如果有，读取其值并转换为 `CHOICE_ACTOR` 枚举。当前代码中确认了两种模式：

- **CARD**（默认值 0）：使用标准手牌 Actor（`ForceLoadHandActor`），正常显示卡牌外观。
- **HERO**（值 2）：调用 `LoadHeroChoiceCardActor()`，以英雄卡牌的形式渲染选项——显示英雄头像和英雄能力边框等 Hero 风格的 UI 元素。

代码中的 `choice_ACTOR > CHOICE_ACTOR.CARD && choice_ACTOR == CHOICE_ACTOR.HERO` 是双重条件：先排除 CARD（0），再确认等于 HERO（2）。如果值不是 HERO（比如值是 1 或其他值），会 fallthrough 到 else 分支，按 CARD 处理。

值的来源：dbf 的 CARD_TAG 中为 3 张卡配置了 `value=2`（对应 `CHOICE_ACTOR.HERO`），推测由服务端下发到来源实体。客户端只读取，不写入。`CHOICE_ACTOR` 枚举的值 0 和 2 之间存在 gap（值 1 未在 dbf 和当前代码中出现），推测枚举中可能有值 1 对应另一种 Actor 类型，但具体含义未在客户端代码中确认，dbf 中也无对应记录。

## 代码引用

### ChoiceCardMgr.cs — `LoadChoiceCard()`（行：898-913）

```csharp
CHOICE_ACTOR choice_ACTOR = CHOICE_ACTOR.CARD;
if (source.HasTag(GAME_TAG.CHOICE_ACTOR_TYPE))
{
    choice_ACTOR = (CHOICE_ACTOR)source.GetTag(GAME_TAG.CHOICE_ACTOR_TYPE);
}
if (choice_ACTOR > CHOICE_ACTOR.CARD && choice_ACTOR == CHOICE_ACTOR.HERO)
{
    this.LoadHeroChoiceCardActor(source, entity, card);
    card.ActivateHandStateSpells(false);
}
else
{
    card.ForceLoadHandActor(false);
    card.ActivateHandStateSpells(false);
}
```

HasTag + GetTag 读取枚举值。双重条件 `> CARD && == HERO` 确保只有值 2 走英雄 Actor 路径，其他所有非 CARD 值（如值 1）会走 else 分支使用标准 Actor。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CHOICE_NAME_DISPLAY_TYPE | 1687 | 同为 Choice Card 体系的 tag，控制选项名称显示方式。两者都在 `ChoiceCardMgr` 中通过 source entity tag 驱动不同的 UI 分支，但控制不同维度（名称 vs Actor） |

## 值语义

**类型**：枚举（`CHOICE_ACTOR`）

| 值 | 含义 |
|----|------|
| 0 / CARD | 标准卡牌 Actor（默认） |
| 2 / HERO | 英雄卡牌 Actor，显示英雄风格的 UI 元素 |

dbf 中 3 张卡全部配置为 `value=2`（HERO）。`CHOICE_ACTOR` 枚举在值 0 和 2 之间有 gap（值 1），推测可能存在另一种 Actor 类型，但当前客户端代码和 dbf 中均未确认其含义。
