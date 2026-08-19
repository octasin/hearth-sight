# ZONES_REVEALED (348)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

ZONES_REVEALED 是一个布尔标记 tag。当玩家实体拥有此 tag 时，`Player.IsRevealed()` 返回 true，从而使该玩家的信息对当前客户端可见。从名称推断，"ZONES_REVEALED"指该玩家的区域（手牌、牌库等）被强制揭示，绕过正常的情报隐藏规则。具体揭示后的 UI 行为（哪些 UI 组件受影响）未在客户端代码中暴露。

触发时机：在 `Player.IsRevealed()` 方法中读取。此方法是判断一个玩家是否对当前客户端"已揭示"的核心入口。正常条件下只有友方玩家或观战者能看到完整信息；ZONES_REVEALED tag 提供了第三条揭示路径——即使是非友方玩家，只要该玩家实体挂上了此 tag，`IsRevealed()` 就会返回 true。注意：`IsRevealed()` 本身不区分调用目标是否为敌方；tag 的揭示效果叠加在友方/观战者判断之上，任意玩家实体拥有此 tag 都会被揭示。

值的来源：此 tag 在 dbf 中无记录，全部 0 条 CARD_TAG，说明它不是卡牌静态属性。推测由服务端在特定游戏效果（如揭示类法术）触发时写入。写入方未在客户端代码中。

## 代码引用

### Player.cs -- `IsRevealed()`（行：267-269）
```csharp
// Token: 0x06005827 RID: 22567 RVA: 0x000AE7C3 File Offset: 0x000AC9C3
public new bool IsRevealed()
{
    return this.IsFriendlySide() || SpectatorManager.Get().IsSpectatingPlayer(this.m_gameAccountId) || base.HasTag(GAME_TAG.ZONES_REVEALED);
}
```
`IsRevealed()` 是判断玩家是否应暴露信息的入口方法。三个条件满足任一即返回 true：(1) 友方玩家（天然揭示）、(2) 当前为观战者、(3) 玩家实体拥有 ZONES_REVEALED tag。第三个条件使任意玩家只要挂上了此 tag 就会被"揭示"，不受友方/观战者限制。

## 关联 tag

无明确关联 tag。相邻枚举值（MULLIGAN_STATE 305、STEADY_SHOT_CAN_TARGET 383、OVERLOAD_THIS_GAME 427）在功能上与此 tag 无已知联系。

## 值语义

**类型**：布尔（推测）

| 值 | 含义 |
|----|------|
| 0 | 正常——区域按常规规则隐藏（默认） |
| 1 | 揭示——该玩家的区域对当前客户端可见 |

推测基于：代码中作为 `HasTag()` 的布尔判断使用，dbf 无记录（纯运行时 tag），模式与项目中其他布尔标记 tag 一致。具体值未在客户端代码中验证。
