# TO_BE_DESTROYED (360)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

TO_BE_DESTROYED 是一个布尔标记 tag，表示实体即将被销毁（destroyed）。当实体拥有此 tag 时，意味着该实体已进入销毁就绪状态，不再参与游戏逻辑。

触发时机：`Entity.IsToBeDestroyed()` 方法封装了 HasTag 检查，供其他游戏系统以条件判断形式查询实体是否标记为待销毁。这是实体的"生死状态"查询接口之一。

值的来源：dbf 无记录（纯运行时 tag）。推测由服务端在实体进入待销毁状态时（如随从生命值归零、法术结算完毕等触发）写入。写入方未在客户端代码中。

## 代码引用

### Entity.cs -- `IsToBeDestroyed()`（行：2495-2498）
```csharp
public bool IsToBeDestroyed()
{
    return base.HasTag(GAME_TAG.TO_BE_DESTROYED);
}
```
布尔条件封装：判断当前实体是否被标记为待销毁状态。这是其他系统（如死亡结算、动画播放、光环移除等）判断实体是否仍在活动状态的查询入口。

### GAME_TAG.cs -- 枚举定义（行：1137）
```csharp
TO_BE_DESTROYED = 360,
```

## 关联 tag

无明确关联 tag。此 tag 是实体的生命周期状态标记，与销毁/死亡系统的其他 tag（如 DEATHRATTLE 相关 tag）在概念上相关但无直接代码引用。

## 值语义

**类型**：布尔（推测）

| 值 | 含义 |
|----|------|
| 0 | 未标记待销毁——实体仍在正常游戏状态中（默认） |
| 1 | 标记待销毁——实体已进入销毁就绪状态，即将从游戏中移除 |

推测基于：代码中作为 `HasTag()` 的布尔判断使用（`IsToBeDestroyed()` 返回 bool），dbf 无记录（纯运行时 tag）。具体值未在客户端代码中验证。
