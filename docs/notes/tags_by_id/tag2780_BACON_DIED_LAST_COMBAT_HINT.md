# BACON_DIED_LAST_COMBAT_HINT (2780)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 1 record (CARD_TAG.json) | `_query_card_tag.py` → 1 card
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

BACON_DIED_LAST_COMBAT_HINT 是酒馆战棋中的一个 UI 提示标记——有此 tag 的实体在鼠标悬停/移开时触发特殊的提示回调。

客户端消费点在 `Card.cs` 的鼠标事件处理中：

1. **OnMousedOver（行 462）**：当鼠标悬停在有此 tag 的实体上时，调用 `ZoneMgr.Get().OnDiedLastCombatMousedOver()`——推测触发"上轮战斗中死亡"的视觉提示。

2. **OnMousedOut（行 586）**：当鼠标移开时，调用 `ZoneMgr.Get().OnDiedLastCombatMousedOut()`——关闭提示。

两处都有 `IsControlledByFriendlySidePlayer()` 前置条件——仅友方实体会触发提示。

dbf 仅 1 条 CARD_TAG 记录（值=1），推测为静态标记。写入方推测在服务端。

## 代码引用

### Card.cs — OnMousedOver（行: 462-465）

```csharp
			if (this.m_entity.IsControlledByFriendlySidePlayer() && this.m_entity.HasTag(GAME_TAG.BACON_DIED_LAST_COMBAT_HINT))
			{
				ZoneMgr.Get().OnDiedLastCombatMousedOver();
			}
```

鼠标悬停时检查此 tag——如有则触发"上轮死亡"提示的显示。

### Card.cs — OnMousedOut（行: 586-589）

```csharp
			if (this.m_entity.IsControlledByFriendlySidePlayer() && this.m_entity.HasTag(GAME_TAG.BACON_DIED_LAST_COMBAT_HINT))
			{
				ZoneMgr.Get().OnDiedLastCombatMousedOut();
			}
```

鼠标移开时检查此 tag——如有则关闭"上轮死亡"提示。

### GAME_TAG.cs — 枚举定义（行: 1945）

```csharp
		BACON_DIED_LAST_COMBAT_HINT = 2780,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId=113001, 值=1（布尔语义），isReferenceTag: 0 |

仅 1 条 CARD_TAG 记录，全量来自 CARD_TAG。

## 关联 tag

无明确关联 tag。此 tag 在 Card.cs 的鼠标事件处理中独立使用，不与同一上下文中的其他 tag 直接交互。

## 值语义

**类型**：布尔（从 `HasTag` 存在性判断推断）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 无提示 |
| 1 或存在此 tag | 鼠标悬停/移开时触发"上轮战斗死亡"提示 |

写入方推测在服务端。
