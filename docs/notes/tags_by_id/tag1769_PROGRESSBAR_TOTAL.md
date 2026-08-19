# PROGRESSBAR_TOTAL (1769)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

PROGRESSBAR_TOTAL 是进度条弹窗的三个参数 tag 之一——表示进度条的目标总数。它与 PROGRESSBAR_PROGRESS(1770) 和 PROGRESSBAR_CARDID(1771) 在同一个代码行中被一起读取，用于创建和填充"PopUpProgressBar"弹窗。

三个 tag 的消费在 Player 的 tag 变更处理中：当某个 tag 变更且 `newValue == 1` 时，实例化进度条预制件并传入当前进度、总数、关联卡牌 ID 和英雄皮肤类型。

写入方未在客户端代码中——这三者由服务端在需要弹出进度条时一起下发（如任务进度、成就进度等）。

## 代码引用

### Player.cs — tag 变更处理（行：1343-1346）

```csharp
if (change.newValue == 1)
{
	AssetLoader.Get().InstantiatePrefab("PopUpProgressBar.prefab:1e74ef51d3388674792ddf7d6233f5d7", AssetLoadingOptions.None).GetComponent<PopUpController>().Populate(base.GetTag(GAME_TAG.PROGRESSBAR_PROGRESS), base.GetTag(GAME_TAG.PROGRESSBAR_TOTAL), base.GetTag(GAME_TAG.PROGRESSBAR_CARDID), CollectionManager.Get().GetHeroPremium(this.m_hero.GetClass()));
	return;
}
```

当某 tag 变更且 newValue==1 时，创建进度条弹窗并填充四个参数：当前进度、总数、关联卡牌 ID、英雄皮肤。PROGRESSBAR_TOTAL 作为第二个参数传给 Populate。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROGRESSBAR_PROGRESS | 1770 | 同组——进度条当前进度值 |
| PROGRESSBAR_CARDID | 1771 | 同组——进度条关联的卡牌 ID |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 整数 | 进度条的总目标值（分母） |

dbf 无记录——纯运行时 tag，值由服务端在弹出进度条时下发。
