# VOODOO_LINK (921)

## 机制

在战场上两个随从之间建立双向链接，用于 UI 视觉效果（连线 spell）。带有此 tag 的实体通过 tag 值（一个 entity ID）指向与之链接的另一个实体。

链接关系是双向的：entity A 的 VOODOO_LINK tag 值指向 entity B 的 entity ID；entity B 也可能通过自身或附魔（enchantment）持有指向 entity A 的 VOODOO_LINK tag（代码中检查了两种持有方式：entity 自身和 enchantment）。

此 tag 的主要消费端是 `VoodooDollLinkSpell`——一个视觉特效 spell，读取链接关系后在两个实体之间播放连线动画。Card.cs 中也有调用，用于在卡牌上激活/取消 VOODOO_LINK 类型的 spell（鼠标悬停激活，离开取消）。

CARD_TAG 中仅 1 条记录（cardId 47287），值为 1。但 tag 值的运行时含义是 entity ID（通常为大数字，如 100+），dbf 中的值 1 可能是一个占位值——实际链接的目标 entity ID 在运行时由附魔或 power 脚本动态设置，不在 dbf 中预定义。

### 值的来源

来自 dbf 卡牌数据（静态定义，值为占位）或运行时由 power 脚本/附魔设置（动态指定目标 entity ID）。代码中可通过 enchantment 携带此 tag（`DoEnchantmentsHaveTag` 检查确认附魔可以添加此 tag）。

### 生命周期

随实体初始化加载（dbf 静态值）。可通过附魔在运行时添加/修改（动态链接）。tag 值表示目标实体的 entity ID——链接在目标实体死亡/移除时失效（VoodooDollLinkSpell 中有 `entity2 != null` 的 null 检查）。链接断开后如何处理旧 tag 值未在客户端代码中确认。

## 代码引用

### VoodooDollLinkSpell.cs — `SetupTargets()`（行：46-83）

```csharp
private void SetupTargets()
{
    this.m_targets.Clear();
    Card sourceCard = base.GetSourceCard();
    if (sourceCard == null) { return; }
    Entity entity = sourceCard.GetEntity();
    if (entity.HasTag(GAME_TAG.VOODOO_LINK))
    {
        Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.VOODOO_LINK));
        if (entity2 != null && entity2.GetCard() != null)
        {
            this.m_targets.Add(sourceCard.gameObject);
            this.m_targets.Add(entity2.GetCard().gameObject);
            return;
        }
    }
    else
    {
        foreach (Entity entity3 in entity.GetAttachments())
        {
            if (entity3.HasTag(GAME_TAG.VOODOO_LINK))
            {
                Entity entity4 = GameState.Get().GetEntity(entity3.GetTag(GAME_TAG.VOODOO_LINK));
                if (entity4 != null && entity4.GetCard() != null)
                {
                    this.m_targets.Add(entity4.GetCard().gameObject);
                }
            }
        }
        if (this.m_targets.Count > 0) { this.m_targets.Add(sourceCard.gameObject); }
    }
}
```

核心链接解析逻辑。tag 值被当作 entity ID 使用（`GetTag(VOODOO_LINK)` → `GetEntity(id)`）。两种链接模式：entity 自身持有 tag（直接解析目标），或 entity 的附魔持有 tag（遍历附魔解析每个持有者的目标）。随后 PlaySpells 对 m_targets 播放连线 FX。

### Card.cs — 行：845-852（激活连线 spell）& 行：876-886（隐藏连线 spell）

鼠标悬停时激活 `SpellType.VOODOO_LINK` 的 spell，离开时取消。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FAN_LINK | 922 | 同文件（Card.cs）中类似模式的连线 tag——HasTag/DoEnchantmentsHaveTag 检查后激活对应 spell 类型 |

## 值语义

**类型**：引用（entity ID）

| 值 | 含义 |
|----|------|
| 0 | 无链接 |
| N (> 0) | 指向 entity ID 为 N 的实体的双向链接。dbf 中的值可能为占位值，运行时由附魔/power 脚本动态更新为实际 entity ID |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 链接何时建立——是 Battlecry/Deathrattle power 脚本还是 aura 效果 | power 脚本逻辑在服务端，客户端只消费已设置的 tag | CARD_TAG 中 1 条记录（cardId 47287）表明至少有一张卡牌使用此 tag |
| 2 | 链接断开后的清理逻辑——目标死亡后 tag 值是否被清空或保留旧 ID | 客户端未展示 tag 清理代码。VoodooDollLinkSpell 有 null 检查作为防御性编程 | 可能在目标死亡时由服务端推送新值 |
| 3 | 链接是否影响 gameplay（如一方受到伤害时另一方也受伤），还是纯视觉效果 | 客户端仅找到 UI spell 消费端。未找到 gameplay 伤害传导逻辑 | 常见的"巫毒娃娃"模式通常有伤害传导，但客户端 C# 中未找到 |
