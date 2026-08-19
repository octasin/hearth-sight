# CURRENT_NEGATIVE_SPELLPOWER (651)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CURRENT_NEGATIVE_SPELLPOWER 是玩家 entity 上的一个数值 tag，记录当前生效的负法术伤害值（即降低法术伤害的 debuff）。在计算玩家实际法术伤害时，客户端将此 tag 从基础法术伤害中减去。

具体计算见 Player.cs 的法术伤害聚合方法：`CURRENT_SPELLPOWER_BASE - CURRENT_NEGATIVE_SPELLPOWER + ...`——负法术伤害会直接抵消正法术伤害，使最终法术伤害降低。

此 tag 还在 OnTagChanged 中被检查——当负法术伤害变化时（如 debuff 被施加或移除），客户端跳过某些 UI 更新返回，避免不必要的渲染。

### 值的来源

纯运行时 tag，由服务端在施加负法术伤害效果时设置。dbf 无记录。

### 生命周期

- **写入**：服务端在施加/移除负法术伤害 debuff 时更新
- **读取**：法术伤害计算时读取（GetTag）；OnTagChanged 中检查变化
- **对局中变化**：随 debuff 施加/移除而增减

## 代码引用

### Player.cs — 法术伤害计算（行：263）

```csharp
return base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE) - base.GetTag(GAME_TAG.CURRENT_NEGATIVE_SPELLPOWER) + num2 + num3 + tag;
```

**消费方式**：GetTag 读取，从基础法术伤害中减去负法术伤害值。num2 和 num3 为物理/临时法术伤害加成，tag 为实体的当前法术伤害。负法术伤害直接作为减法项参与最终计算。

### Player.cs — OnTagChanged 中的 UI 更新拦截（行：1719）

```csharp
if (tag != GAME_TAG.CURRENT_NEGATIVE_SPELLPOWER && tag != GAME_TAG.AMOUNT_HEALED_THIS_GAME && tag != GAME_TAG.NUM_HERO_POWER_DAMAGE_THIS_GAME)
{
    return;
}
```

**消费方式**：OnTagChanged 中通过枚举值比较来过滤——当 CURRENT_NEGATIVE_SPELLPOWER 变化时，不执行返回，继续往下走（推测后续有 UI 相关更新逻辑）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_BASE | 291 | 法术伤害计算的核心加数——正法术伤害，CURRENT_NEGATIVE_SPELLPOWER 从中减去 |
| CURRENT_TEMP_SPELLPOWER_BASE | — | 同为法术伤害计算的参与项，临时法术伤害加成 |

## 值语义

**类型**：数值（负法术伤害量）

推测值为非负整数，表示当前生效的负法术伤害量。在计算中作为减法项出现：`base_spellpower - negative_spellpower`。

dbf 无记录——纯运行时 tag。
