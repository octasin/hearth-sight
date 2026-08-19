# BACON_BUDDY_ENABLED (2518)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 1 record (CARD_TAG.json) | `_query_card_tag.py` → 1 card
>
> 🔵 客户端可验证（GetTag, HasTag 存在）

## 机制

BACON_BUDDY_ENABLED 控制酒馆战棋中"伙伴"（Buddy）系统是否在当前对局中启用。客户端在两处检查此 tag 以决定 UI 行为。

第一处在 `GameState.BattlegroundAllowBuddies()`：检查 game entity 上的此 tag 值是否非 0，并结合本地配置决定是否允许伙伴功能。第二处在 `MulliganManager.IsBaconBuddiesActive()`：同样检查 game entity 是否有此 tag，用于控制起手换牌阶段的伙伴相关 UI。

此 tag 的使用模式与 `BACON_QUESTS_ACTIVE`（2468）和 `BACON_TRINKETS_ACTIVE`（3740）完全一致——三者都在 `GameState` 和 `MulliganManager` 中以相同模式检查，分别是酒馆战棋的三个可选子系统（伙伴/任务/饰品）的总开关。

dbf 仅 1 条记录（cardId 106692, 值 1），推测此 tag 主要由游戏模式/对局参数在运行时动态控制，而非通过卡牌配置静态设置。写入方推测在服务端（对局创建时根据赛季规则设置）。

## 代码引用

### GameState.cs — BattlegroundAllowBuddies（行: 158-162）

```csharp
public bool BattlegroundAllowBuddies()
{
    bool flag = this.m_gameEntity == null || this.m_gameEntity.GetTag(GAME_TAG.BACON_BUDDY_ENABLED) != 0;
    return this.m_battlegroundAllowBuddies && flag;
}
```

此处检查 game entity 上的 BACON_BUDDY_ENABLED 值。若 game entity 为 null（对局尚未初始化）则默认放行（flag = true）；否则要求 tag 值非 0。最终由本地配置 `m_battlegroundAllowBuddies` 和 game entity tag 值共同决定。

### MulliganManager.cs — IsBaconBuddiesActive（行: 3968-3972）

```csharp
private bool IsBaconBuddiesActive()
{
    return GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_BUDDY_ENABLED);
}
```

此处用 `HasTag` 检查 game entity 是否有此 tag（语义等价于 GameState 中的 `GetTag != 0`，仅 API 选择不同）。与 `IsBaconQuestsActive()` 和 `IsBaconTrinketActive()` 结构完全相同，分别检查 BACON_QUESTS_ACTIVE 和 BACON_TRINKETS_ACTIVE。

### GAME_TAG.cs — 枚举定义（行: 77）

```csharp
BACON_BUDDY_ENABLED = 2518,
BACON_EVOLUTION_CARD_ID,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | 值为 1，isReferenceTag: 0 |

仅 1 条 CARD_TAG 记录（cardId: 106692, value: 1）。此 tag 主要由运行时动态控制，dbf 静态记录极少。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_QUESTS_ACTIVE | 2468 | 同一代码模式——GameState 和 MulliganManager 中以相同结构检查，控制酒馆战棋任务系统开关 |
| BACON_TRINKETS_ACTIVE | 3740 | 同一代码模式——GameState 和 MulliganManager 中以相同结构检查，控制酒馆战棋饰品系统开关 |

## 值语义

- 类型：布尔（从代码逻辑 `!= 0` 和 `HasTag` 检查推断）
- 值 = 1（或非 0）：伙伴系统启用
- 值 = 0 或无此 tag：伙伴系统关闭
- 写入方推测由服务端在对局创建时根据赛季/模式规则设置，客户端只读
