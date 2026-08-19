# NUM_HERO_POWER_DAMAGE_THIS_GAME (1025)

## 机制

本局游戏中由英雄技能造成的总伤害的累加统计。挂载在 Player 实体上，属于"本局统计"类 tag。

当此 tag 变化时，Player 的 tag 变更处理器触发 UI 刷新——调用 UpdateHandCardPowersText() 重绘手牌中的攻击力/法术伤害数值。tag 的客户端确认消费端为此 UI 刷新路径（服务端可能另有读取，客户端无法确认）。

它在 Player 的 OnTagChanged 级联判断中与 CURRENT_NEGATIVE_SPELLPOWER 和 AMOUNT_HEALED_THIS_GAME 归入同一分支——三者都是"本局累计"类统计，变更后刷新手牌卡牌数值文本。

### 值的来源

服务端计算并设置。客户端代码中未找到 SetTag 调用。

### 生命周期

对局中随英雄技能造成伤害而递增。由服务端管理，客户端只读。

## 代码引用

### Player.cs — OnTagChanged 处理器（行：1717-1740）
```csharp
// 在 Player 的 tag 变更处理器中
if (tag <= GAME_TAG.NUM_HERO_POWER_DAMAGE_THIS_GAME)
{
    if (tag != GAME_TAG.CURRENT_NEGATIVE_SPELLPOWER
        && tag != GAME_TAG.AMOUNT_HEALED_THIS_GAME
        && tag != GAME_TAG.NUM_HERO_POWER_DAMAGE_THIS_GAME)
    {
        return;
    }
}
// ... 继续往下到 ...
IL_3CA:
this.UpdateHandCardPowersText(false);
return;
```
当 tag 值变化时，Player 的变更处理器检查是否为三个"本局统计"tag 之一（CURRENT_NEGATIVE_SPELLPOWER、AMOUNT_HEALED_THIS_GAME、NUM_HERO_POWER_DAMAGE_THIS_GAME），满足条件则执行 UpdateHandCardPowersText(false) 刷新 UI。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_NEGATIVE_SPELLPOWER | 651 | 同一分支：均为"本局累计"统计，变更后刷新手牌数值 |
| AMOUNT_HEALED_THIS_GAME | 958 | 同一分支：均为"本局累计"统计，变更后刷新手牌数值 |
| ALL_HEALING_DOUBLE | 1058 | 相邻分支：同为 Player tag 变更处理器中的统计类 tag |

## 值语义

**类型**：整数（累计伤害值）

| 值 | 含义 |
|----|------|
| 0 | 对局初始值——本局尚未造成任何英雄技能伤害 |
| N (N > 0) | 本局英雄技能造成的累计伤害 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 此 tag 的消费端是否仅为 UI 显示 | 客户端代码中仅找到 OnTagChanged → UpdateHandCardPowersText 这一条路径。但无法确认是否有其他脚本通过 tag ID 数值直接访问 | 搜索范围：Assembly-CSharp 的 4093 个 .cs 文件中按 tag 名称搜索，未发现其他 HasTag/GetTag/SetTag 调用 |
| 2 | 是否包含升级后的英雄技能造成的伤害 | 服务端逻辑 | tag 名为"英雄技能伤害"（HERO_POWER_DAMAGE），未区分基础/升级技能 |
| 3 | 是否在特定游戏模式下才激活 | 无 dbf 记录（CARD_TAG 0 条），说明不由卡牌定义驱动 | Player 的 OnTagChanged 对所有游戏模式统一生效 |
