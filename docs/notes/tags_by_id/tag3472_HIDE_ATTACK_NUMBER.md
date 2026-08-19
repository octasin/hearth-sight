# HIDE_ATTACK_NUMBER (3472)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` -> 17 records (CARD_TAG.json) | `_query_card_tag.py` -> 17 cards
> Blue circle 客户端可验证

## 机制

此 tag 控制随从卡牌上攻击力数字的显示。与 `HIDE_HEALTH_NUMBER`（3471）配对使用，当值为 1 时，客户端的攻击力文本被替换为空字符串。

客户端消费在四个位置，与 HIDE_HEALTH_NUMBER 共享几乎完全对称的代码路径：

1. **`Actor` 攻击力文本设置**（行 2931）：在设置 EntityDef 攻击力文本时，如果实体有 HIDE_ATTACK_NUMBER，将 `m_attackTextMesh.Text` 设为空字符串。

2. **`Actor.UnityUpdate()` 攻击力更新**（行 2957）：在运行时更新攻击力显示时，同样检查此 tag 并设置空字符串。

3. **`TeammateViewer`**（行 359）：队友观战模式中同步随从状态时，读取此 tag 传递。

4. **`ZilliaxDeckSideboardTray`** + **`ZilliaxSideboardDeck`**（行 256/387）：Zilliax 预览构建时重置为 0。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——17 张卡牌带有此 tag（与 HIDE_HEALTH_NUMBER 相同的 17 张）。Zilliax 系统中预览构建时动态重置为 0。

### 生命周期

卡牌在 dbf 中静态配置。客户端在显示随从攻击力文本时读取。Zilliax 预览构建时覆盖此值。

## 代码引用

### Actor.cs — 攻击力文本设置（行：2931-2933）

```csharp
if (entityDef.HasTag(GAME_TAG.HIDE_ATTACK_NUMBER))
{
    text = string.Empty;
}
```

设置 EntityDef 攻击力文本。如果有 HIDE_ATTACK_NUMBER，text 设为空字符串。对英雄实体不生效（`if (!entityDef.IsHero())` 守卫）。实际赋值给 `m_attackTextMesh` 在后续代码中。

### Actor.cs — `UnityUpdate()` 攻击力更新（行：2957-2959）

```csharp
if (entityDef.HasTag(GAME_TAG.HIDE_ATTACK_NUMBER))
{
    text2 = string.Empty;
}
```

运行时每帧更新攻击力显示。同样检查 HIDE_ATTACK_NUMBER——存在则 text2 为空。

### TeammateViewer.cs — 队友同步（行：359）

```csharp
entityActor.UpdateMinionAtkText(entityDef.GetATK(), entityData.Attack, true, entityDef.HasTag(GAME_TAG.HIDE_ATTACK_NUMBER));
```

队友观战模式中同步攻击力状态。

### ZilliaxSideboardDeck.cs — Zilliax 预览（行：387）

```csharp
map[GAME_TAG.HIDE_ATTACK_NUMBER] = 0;
```

Zilliax 自定义卡牌预览构建时，重置为 0——预览模式始终显示攻击力。

### GAME_TAG.cs — 枚举定义（行：1335）

```csharp
HIDE_ATTACK_NUMBER = 3472,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_HEALTH_NUMBER | 3471 | 姐妹 tag——隐藏生命值数字。完全对称的代码模式 |
| HIDE_STATS | — | 隐藏全部属性。HIDE_ATTACK_NUMBER 是其细分版本 |
| HIDE_COST | 684 | 另一隐藏类 tag——隐藏费用数字 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常显示攻击力数字 |
| 1 | 隐藏攻击力数字——攻击力文本为空字符串 |

### dbf 记录

17 张卡牌在 CARD_TAG 中配置此 tag（与 HIDE_HEALTH_NUMBER 相同数量）。推测为同一批 Zilliax 模块卡牌，同时隐藏攻击力和生命值。
