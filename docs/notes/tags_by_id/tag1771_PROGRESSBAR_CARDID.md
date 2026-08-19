# PROGRESSBAR_CARDID (1771)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

PROGRESSBAR_CARDID 是进度条弹窗的三个参数 tag 之一——表示进度条关联的卡牌 ID（用于显示卡牌图标/名称）。它与 PROGRESSBAR_PROGRESS(1770) 和 PROGRESSBAR_TOTAL(1769) 在同一个代码行中被一起读取，作为 `PopUpController.Populate()` 的第三个参数。

三个 tag 的消费在 Player 的 tag 变更处理中：当某个 tag 变更且 `newValue == 1` 时触发进度条弹窗。

写入方未在客户端代码中——值由服务端在需要弹出进度条时下发。

## 代码引用

### Player.cs — tag 变更处理（行：1343-1346）

```csharp
if (change.newValue == 1)
{
	AssetLoader.Get().InstantiatePrefab("PopUpProgressBar.prefab:1e74ef51d3388674792ddf7d6233f5d7", AssetLoadingOptions.None).GetComponent<PopUpController>().Populate(base.GetTag(GAME_TAG.PROGRESSBAR_PROGRESS), base.GetTag(GAME_TAG.PROGRESSBAR_TOTAL), base.GetTag(GAME_TAG.PROGRESSBAR_CARDID), CollectionManager.Get().GetHeroPremium(this.m_hero.GetClass()));
	return;
}
```

Populate 的第三个参数——关联卡牌 ID。用于在进度条弹窗中显示对应卡牌的图标或名称。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROGRESSBAR_PROGRESS | 1770 | 同组——进度条当前进度值 |
| PROGRESSBAR_TOTAL | 1769 | 同组——进度条目标总数 |

## 值语义

**类型**：数值（卡牌 ID 引用）

| 值 | 含义 |
|----|------|
| 整数 | 关联的卡牌 ID，用于在进度条弹窗中显示 |

dbf 无记录——纯运行时 tag，值由服务端在弹出进度条时下发。
