# PROGRESSBAR_SHOW (1772)

> **Tier 1** 🟡 (部分可见) | `_query_tag_index.py` -> in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

PROGRESSBAR_SHOW 是一个客户端视觉标记 tag，用于触发玩家头像上的进度条弹窗。当 tag 值变为 1 时，客户端实例化 `PopUpProgressBar` 预制体，并从三个关联 tag（PROGRESSBAR_PROGRESS、PROGRESSBAR_TOTAL、PROGRESSBAR_CARDID）读取显示数据填充弹窗。

从代码行为推断，这是一个纯视觉标记——仅驱动 UI 显示，写入方未在客户端代码中找到，推测由服务端在对局中根据特定条件（如任务进度更新）设置。

## 代码引用

### Player.cs — `OnTagChanged()` / `OnFriendlyPlayerTagChanged()`（行：1333-1349）

```csharp
else if (tag != GAME_TAG.PROGRESSBAR_SHOW)
{
    if (tag != GAME_TAG.CARD_BACK_OVERRIDE)
    {
        return;
    }
    goto IL_608;
}
else
{
    if (change.newValue == 1)
    {
        AssetLoader.Get().InstantiatePrefab("PopUpProgressBar.prefab:1e74ef51d3388674792ddf7d6233f5d7", AssetLoadingOptions.None).GetComponent<PopUpController>().Populate(base.GetTag(GAME_TAG.PROGRESSBAR_PROGRESS), base.GetTag(GAME_TAG.PROGRESSBAR_TOTAL), base.GetTag(GAME_TAG.PROGRESSBAR_CARDID), CollectionManager.Get().GetHeroPremium(this.m_hero.GetClass()));
        return;
    }
    return;
}
```

当 tag 变化为 PROGRESSBAR_SHOW 且 `newValue == 1` 时，显示进度条弹窗并读取 PROGRESSBAR_PROGRESS（当前进度）、PROGRESSBAR_TOTAL（总数）、PROGRESSBAR_CARDID（关联卡牌 ID）三个 tag 填充 UI。

### GAME_TAG.cs — 枚举定义（行：153）

```csharp
PROGRESSBAR_SHOW,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROGRESSBAR_PROGRESS | 1770 | 提供进度条弹窗的当前进度数值 |
| PROGRESSBAR_TOTAL | 1769 | 提供进度条弹窗的总量数值 |
| PROGRESSBAR_CARDID | 1771 | 提供进度条弹窗关联的卡牌 ID |
| PROGRESSBAR_TEXT | 1773 | 推测提供进度条弹窗的文本标签（枚举相邻，无客户端代码） |
| CARD_BACK_OVERRIDE | 2637 | 同一 switch 分支的相邻 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不显示进度条 |
| 1 | 显示进度条弹窗 |

从代码 `if (change.newValue == 1)` 推断，只有值 1 触发行为，0 不触发。未发现其他值的使用。tag 写入为 1 后是否会被服务端重置为 0（弹窗关闭后），客户端代码中未暴露。
