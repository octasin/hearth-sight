# SKIP_ARMOR_ANIMATION (3837)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

SKIP_ARMOR_ANIMATION 是一个控制是否跳过护甲动画的布尔型 tag。在 Actor 的 `IsSkipArmorAnimationActive()` 方法中检查——如果实体有此 tag，则跳过护甲相关动画的播放。

判断逻辑是双重的：`entity.HasTag(SKIP_ARMOR_ANIMATION) | m_skipArmorAnimation`，即 tag 值或本地标志 `m_skipArmorAnimation`（通过 `SetSkipArmorAnimationActive()` 设置的客户端本地状态）任一为真即跳过。tag 提供了由服务端/卡牌数据驱动的动画跳过能力，而 `m_skipArmorAnimation` 是客户端运行时设置的临时标志。

### 值的来源

dbf 中 2 张卡牌（cardId 112846, 125467）在 CARD_TAG 中静态设置为 1。推测此值是对局中不变的静态卡牌属性——出厂时即决定是否跳过护甲动画。运行时也可能由服务端动态设置。

### 生命周期

客户端读取（HasTag），除 `m_skipArmorAnimation` 外不写入。推测值基本不变。

## 代码引用

### Actor.cs — `IsSkipArmorAnimationActive()`（行 7577-7585）

```csharp
public bool IsSkipArmorAnimationActive()
{
	bool flag = false;
	if (this.m_entity != null)
	{
		flag = this.m_entity.HasTag(GAME_TAG.SKIP_ARMOR_ANIMATION);
	}
	return flag | this.m_skipArmorAnimation;
}
```

在 Actor 中通过 HasTag 检查实体上的 SKIP_ARMOR_ANIMATION tag。返回值为 tag 值与本地标志 `m_skipArmorAnimation` 的按位或——任一为真即跳过动画。`m_skipArmorAnimation` 可通过 `SetSkipArmorAnimationActive(bool)` 独立设置。

## 关联 tag

无明确关联 tag——此 tag 在代码中独立使用，未见与其他 tag 的协同。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常播放护甲动画 |
| 1 | 跳过护甲动画 |

## dbf

CARD_TAG.json 中有 2 条记录：cardId 112846 和 125467，值均为 1。非 isReferenceTag、非 isPowerKeywordTag。
