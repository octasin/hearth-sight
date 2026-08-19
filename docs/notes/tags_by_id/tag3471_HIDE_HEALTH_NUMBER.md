# HIDE_HEALTH_NUMBER (3471)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` -> 17 records (CARD_TAG.json) | `_query_card_tag.py` -> 17 cards
> Blue circle 客户端可验证

## 机制

此 tag 控制随从卡牌上生命值数字的显示。当值为 1 时，客户端的血量文本被替换为空字符串，视觉上隐藏了生命值数字（但生命值本身仍然存在并生效——`GetHealth()` 仍然返回正确值）。

客户端消费在四个位置：

1. **`Actor.UpdateMinionHealthText()`**（行 2994）：在 `SetDefHealth()` 中设置 EntityDef 生命值文本时，如果实体有 HIDE_HEALTH_NUMBER，将 `m_healthTextMesh.Text` 设为空字符串。

2. **`Actor.UpdateMinionHealthText()` 另一过载**（行 3233）：在对局中更新血量显示时，将 `hideHealthNumber` 参数传递给 `UpdateMinionHealthText()`。该方法内部同样将血量文本设为空字符串（若 tag 存在）。

3. **`TeammateViewer`**（行 354）：在队友观战模式中同步随从状态时，读取 `entityDef.HasTag(GAME_TAG.HIDE_HEALTH_NUMBER)` 传递给 `UpdateMinionHealthText()`。

4. **`ZilliaxDeckSideboardTray`** + **`ZilliaxSideboardDeck`**（行 257/388）：在构建 Zilliax 自定义预览时，将此 tag 显式设为 0——预览模式下始终显示生命值数字。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——17 张卡牌带有此 tag。Zilliax 系统中预览构建时动态重置为 0（覆盖 dbf 值）。

### 生命周期

卡牌在 dbf 中静态配置。客户端在显示随从生命值文本时读取（每次刷新）。Zilliax 预览构建时覆盖此值。

## 代码引用

### Actor.cs — `SetDefHealth()`（行：2994-3000）

```csharp
if (entityDef.HasTag(GAME_TAG.HIDE_HEALTH_NUMBER))
{
    this.m_healthTextMesh.Text = string.Empty;
    return;
}
string attackOrHealthStringAndDoLargeNumberFormatting = this.GetAttackOrHealthStringAndDoLargeNumberFormatting(entityDef.GetTag(GAME_TAG.HEALTH));
this.m_healthTextMesh.Text = attackOrHealthStringAndDoLargeNumberFormatting;
this.SetFontSettingsForPlatform(this.m_healthTextMesh, false);
```

设置 EntityDef 阶段的生命值文本。如果有 HIDE_HEALTH_NUMBER，文本设为空字符串并提前返回——跳过正常的格式化流程。

### Actor.cs — `UpdateMinionHealthText()` 重载 2（行：3233）

```csharp
this.UpdateMinionHealthText(this.m_entity.GetDefHealth(), this.m_entity.GetHealth(), this.m_entity.GetDamage(), false, this.m_entity.HasTag(GAME_TAG.HIDE_HEALTH_NUMBER));
```

对局中血量变化时更新血量显示。将 `HasTag(HIDE_HEALTH_NUMBER)` 作为 `hideHealthNumber` 参数传入，方法内部据此决定是否显示血量数字。

### TeammateViewer.cs — 队友状态同步（行：354）

```csharp
entityActor.UpdateMinionHealthText(entityDef.GetHealth(), entityData.Health, damage, true, entityDef.HasTag(GAME_TAG.HIDE_HEALTH_NUMBER));
```

队友观战模式中同步随从状态数据。同样从 EntityDef 读取 HIDE_HEALTH_NUMBER 传递。

### ZilliaxSideboardDeck.cs — Zilliax 预览（行：388，与 ZilliaxDeckSideboardTray.cs:257 相同模式）

```csharp
map[GAME_TAG.HIDE_HEALTH_NUMBER] = 0;
```

Zilliax 自定义卡牌预览构建时，将 HIDE_HEALTH_NUMBER 重置为 0——预览模式下始终显示生命值数字，不隐藏。

### GAME_TAG.cs — 枚举定义（行：1331）

```csharp
HIDE_HEALTH_NUMBER = 3471,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_ATTACK_NUMBER | 3472 | 姐妹 tag——隐藏攻击力数字。相同的代码模式，配对使用 |
| HIDE_STATS | — | 隐藏全部属性（攻击+生命）。HIDE_HEALTH_NUMBER 是其细分版本。GAME_TAG.cs 行 1213（需验证数值） |
| HIDE_COST | 684 | 另一隐藏类 tag——隐藏费用数字 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常显示生命值数字 |
| 1 | 隐藏生命值数字——血量文本为空字符串 |

### dbf 记录

17 张卡牌在 CARD_TAG 中配置此 tag。配对 tag `HIDE_ATTACK_NUMBER`（3472）同样为 17 张卡牌（推测是同一批 Zilliax 模块卡牌）。
