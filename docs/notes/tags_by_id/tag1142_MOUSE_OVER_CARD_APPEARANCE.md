# MOUSE_OVER_CARD_APPEARANCE (1142)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 97 records (CARD_TAG.json) | `_query_card_tag.py` → 97 cards

## 机制

MOUSE_OVER_CARD_APPEARANCE 控制鼠标悬停在卡牌上时显示的"幻影卡牌"（GhostCard）视觉效果类型。

客户端消费代码在 `BigCard.SetupActor()` 方法中。该方法读取此 tag 的值并强制转换为 `GhostCard.Type` 枚举：

```csharp
GhostCard.Type ghostType = (GhostCard.Type)entity.GetTag(GAME_TAG.MOUSE_OVER_CARD_APPEARANCE);
```

然后调用 `actor.GhostCardEffect(ghostType, ...)` 将对应类型的幻影效果应用到 Actor 上。如果卡牌处于休眠状态（DORMANT），则覆盖为 `GhostCard.Type.DORMANT`。

CARD_TAG 中有 97 条记录，所有记录的 tagValue 都是 4。从名称推断，GhostCard.Type 可能有多种视觉变体（不同的发光/透明/描边效果），值 4 对应其中一种特定的悬停外观。

此 tag 与 ALTERNATE_MOUSE_OVER_CARD (1132) 在 BigCard.SetupActor 中相邻行读取——前者控制显示的内容（哪张卡），后者控制显示的外观效果。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 97 条记录，全部值为 4。

### 生命周期

卡牌的静态属性——对局初始化时由服务端设置，对局中不变。

## 代码引用

### BigCard.cs — `SetupActor()`（行：1944-1949）
```csharp
GhostCard.Type ghostType = (GhostCard.Type)entity.GetTag(GAME_TAG.MOUSE_OVER_CARD_APPEARANCE);
if (card.GetEntity().IsDormant())
{
    ghostType = GhostCard.Type.DORMANT;
}
actor.GhostCardEffect(ghostType, entity.GetPremiumType(), false);
```
读取此 tag 的值作为 GhostCard.Type 枚举，调用 `GhostCardEffect` 设置幻影卡牌外观。休眠(DORMANT)状态会覆盖此设置——确保休眠视觉效果优先于自定义外观。

### BigCard.cs — 与 ALTERNATE_MOUSE_OVER_CARD 相邻使用（行：1952）
```csharp
int num = entity.GetTag(GAME_TAG.ALTERNATE_MOUSE_OVER_CARD);
```
在同一个方法中，MOUSE_OVER_CARD_APPEARANCE 设置外观，ALTERNATE_MOUSE_OVER_CARD 设置内容——两者共同决定鼠标悬停时玩家看到什么。

### GAME_TAG.cs — 枚举定义
```csharp
MOUSE_OVER_CARD_APPEARANCE = 1142,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ALTERNATE_MOUSE_OVER_CARD | 1132 | 同上下文：BigCard.SetupActor 中相邻行读取——ALTERNATE 控制显示哪张卡，APPEARANCE 控制视觉风格 |
| DORMANT | — | 覆盖逻辑：休眠状态会覆盖 MOUSE_OVER_CARD_APPEARANCE 的效果 |

## 值语义

**类型**：枚举（GhostCard.Type）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 默认幻影卡牌外观 |
| 4 | 特定幻影外观（CARD_TAG 中 97 条记录的唯一值——从名称推断可能是半透明/发光效果） |

> **注意**：GhostCard.Type 枚举的完整定义未在客户端代码中找到——枚举值的确切视觉含义（如 0=DEFAULT, 1=TRANSPARENT, 4=某种特殊效果 等）需要查看 Unity 资源或枚举定义文件确认。
