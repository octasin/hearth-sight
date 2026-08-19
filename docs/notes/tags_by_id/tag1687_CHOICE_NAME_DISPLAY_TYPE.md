# CHOICE_NAME_DISPLAY_TYPE (1687)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 3 records (CARD_TAG.json) | `_query_card_tag.py` → 3 cards
> 🔵 客户端可验证（GetTag, HasTag）

## 机制

此 tag 控制"选择卡牌"（Choice Card）界面中，选项名称的显示方式。它是一个枚举值，驱动 `ChoiceCardMgr` 中的名称显示逻辑。

在 `ChoiceCardMgr.UpdateChoiceNameText()` 中，系统检查选项的 **source entity**（即发起 Choice Card 效果的来源实体——持有 CHOICE 类型卡牌的实体）是否带有此 tag。如果有，读取其值并转换为 `CHOICE_NAME_DISPLAY` 枚举，然后根据枚举值选择不同的名称显示策略：

- **PLAYER**：显示对应玩家名称（而非卡牌名称）。通过选项目标实体（entity）的 `PLAYER_ID` 查找对应玩家，展示 `GetBestNameForPlayer()` 返回的名称。从名称推断，推测此模式用于需要隐藏选项背后具体卡牌身份、只暴露"这是哪个玩家的选择"的场景。
- **INVALID**（默认/无此 tag）：不修改名称显示，保持默认行为。

值的来源：dbf 的 CARD_TAG 中为 3 张卡配置了 `value=1`（对应 `CHOICE_NAME_DISPLAY.PLAYER`），推测由服务端下发到实体。客户端只读取，不写入。

## 代码引用

### ChoiceCardMgr.cs — `UpdateChoiceNameText()`（行：960-973）

```csharp
CHOICE_NAME_DISPLAY choice_NAME_DISPLAY = CHOICE_NAME_DISPLAY.INVALID;
if (source.HasTag(GAME_TAG.CHOICE_NAME_DISPLAY_TYPE))
{
    choice_NAME_DISPLAY = (CHOICE_NAME_DISPLAY)source.GetTag(GAME_TAG.CHOICE_NAME_DISPLAY_TYPE);
}
switch (choice_NAME_DISPLAY)
{
case CHOICE_NAME_DISPLAY.PLAYER:
{
    int tag = entity.GetTag(GAME_TAG.PLAYER_ID);
    if (tag == 0)
    {
        tag = entity.GetTag(GAME_TAG.PLAYER_ID_LOOKUP);
    }
    actor.SetNameText(GameState.Get().GetGameEntity().GetBestNameForPlayer(tag));
    actor.SetNameTextActive(true);
    // ...
}
```

HasTag 检查 + GetTag 读取枚举值，驱动 switch 分支。`source` 是持有 Choice Card 的来源实体（发起选项的实体），`entity` 是选项指向的目标实体。PLAYER 分支通过目标实体的 PLAYER_ID 查找玩家名称。代码中仅展示了 PLAYER 分支的完整代码；枚举定义可能包含其他值（如 CARD_NAME、CUSTOM_NAME 等），但在此文件的其他 switch case 中未出现。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | 在 `CHOICE_NAME_DISPLAY.PLAYER` 分支中从目标实体读取，用于查找玩家名称 |
| PLAYER_ID_LOOKUP | 1747 | PLAYER_ID 为 0 时的 fallback，同样从目标实体读取 |

## 值语义

**类型**：枚举（`CHOICE_NAME_DISPLAY`）

| 值 | 含义 |
|----|------|
| 0 / INVALID | 默认行为，不修改名称显示 |
| 1 / PLAYER | 显示为目标实体对应的玩家名称 |

dbf 中 3 张卡全部配置为 `value=1`（PLAYER）。推测 `CHOICE_NAME_DISPLAY` 枚举可能还有其他值（如显示卡牌原名、自定义名称等），但当前客户端代码中仅确认了 PLAYER 和 INVALID 两个分支。
