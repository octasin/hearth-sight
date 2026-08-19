# JADE_GOLEM (441)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 52 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 51 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

JADE_GOLEM 是玉莲帮（Jade Lotus）体系中追踪玩家已召唤玉魔像次数的计数器 tag。每次玩家召唤玉魔像，服务端将此 tag 的值递增，下一个玉魔像的身材基于此值计算。

客户端核心消费点在 `Entity.GetJadeGolem()` 中：读取玩家控制者的 JADE_GOLEM tag 值，加 1 后作为下一个玉魔像的召唤计数（上限 30），公式为 `Mathf.Min(controller.GetTag(GAME_TAG.JADE_GOLEM) + 1, 30)`。这意味着：
- 第 1 次召唤时，JADE_GOLEM = 0，`GetJadeGolem()` 返回 1（身材 1/1）
- 第 2 次召唤时，JADE_GOLEM = 1，返回 2（身材 2/2）
- 以此类推，上限 30/30

在 `Player.OnTagChanged()` 中，JADE_GOLEM 有一个 enum_only 引用——当 tag 是 JADE_GOLEM 时跳过 RED_MANA_CRYSTALS 的水晶处理逻辑（`tag != GAME_TAG.JADE_GOLEM` 为 false 时不进入该分支，其余处理由方法其他部分接管）。写入方由服务端控制（tag 值随玉魔像召唤递增）。

dbf 中有 51 条 CARD_TAG 记录（全部值 = 1，其中 47 条 isReferenceTag），分布在 51 张玉莲帮相关卡牌上。另有 1 条 KEYWORD_TEXT 记录（`GLOBAL_KEYWORD_JADE_GOLEM`），提供游戏内的关键词文本。

## 代码引用

### Entity.cs — `GetJadeGolem()`（行：2633-2645）

```csharp
public int GetJadeGolem()
{
    global::Player controller = this.GetController();
    if (controller != null)
    {
        return Mathf.Min(controller.GetTag(GAME_TAG.JADE_GOLEM) + 1, 30);
    }
    Log.Gameplay.PrintError("Failed to find controller for entity: {0}", new object[]
    {
        this.ToString()
    });
    return 1;
}
```

读取玩家的 JADE_GOLEM tag 值，加 1 后上限为 30，用于确定下一个玉魔像的身材。注意此方法在 Entity 上（可能是玉魔像随从实体），它通过 `GetController()` 获取所属玩家再读 tag。

### Player.cs — `OnTagChanged()` 分支（行：1657）

```csharp
else if (tag != GAME_TAG.JADE_GOLEM)
{
    if (tag != GAME_TAG.RED_MANA_CRYSTALS)
    {
        return;
    }
    ManaCrystalMgr.Get().TurnCrystalsRed(change.oldValue, change.newValue);
    return;
}
```

JADE_GOLEM 变化时（tag == JADE_GOLEM 即条件为 false），跳过此分支。这是在 Player 的 tag 变化回调中对玉魔像计数的特殊处理——该分支用于 RED_MANA_CRYSTALS，JADE_GOLEM 变化时不应触发红色水晶逻辑。

### GAME_TAG.cs — 枚举定义（行：1289）

```csharp
JADE_GOLEM = 441,
```

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 尚未召唤过玉魔像，下一个为 1/1 |
| 1 | 已召唤 1 次，下一个为 2/2 |
| N | 已召唤 N 次，下一个为 min(N+1, 30)/min(N+1, 30) |

最大有效召唤次数为 30（代码硬上限 `Mathf.Min(..., 30)`）。tag 值由服务端递增。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 51 | 全部值 = 1，47 条 isReferenceTag: true，分布在 51 张玉莲帮相关卡牌 |
| KEYWORD_TEXT | 1 | m_name: `GLOBAL_KEYWORD_JADE_GOLEM`, m_noteDesc: "Jade Golem" |

所有 CARD_TAG 均为值 1 的标记——卡牌具有"玉魔像"机制标签（isReferenceTag），而非直接设置 JADE_GOLEM 计数值。实际计数由运行时维护。

## 关联 tag

无明确关联 tag。JADE_GOLEM 计数器独立运作，客户端代码中未发现与其他 tag 的直接交互。
