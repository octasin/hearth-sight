# PLAYER_TAG_THRESHOLD_TAG_ID (1115)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 8 records (CARD_TAG.json) | `_query_card_tag.py` → 8 cards

## 机制

PLAYER_TAG_THRESHOLD_TAG_ID 是 PlayerTagThresholdCardTextBuilder 卡牌文本构建系统的参数 tag。它的值本身也是一个 tag ID——指定需要检查玩家（controller）的哪个 tag 来判断阈值条件是否达成。

该 tag 与 PLAYER_TAG_THRESHOLD_VALUE (1116) 协同工作：

1. 文本构建器读取 PLAYER_TAG_THRESHOLD_TAG_ID 的值，得到目标 tag（如 958 = `NUM_HERO_POWER_DAMAGE_THIS_GAME`、1025 = `NUM_HERO_POWER_DAMAGE_THIS_GAME` 等）
2. 查询 controller 上的该 tag 当前值（`controller.GetTag(tag)`）作为 `num`
3. 与 PLAYER_TAG_THRESHOLD_VALUE 比较
4. 若 `num >= threshold`：显示阈值达成后的文本（`@` 标记之后的部分）
5. 若 `num < threshold`：显示阈值未达成的文本（`@` 标记之间的部分），并用 `threshold - num` 替换占位符

CARD_TAG 中有 8 条记录，tagValue 为目标 tag ID（如 412、958、1025、1780、1828），表示不同卡牌检查不同的玩家计数器。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 8 条记录，每条记录的值是一个 tag ID（指向玩家计数器 tag）。

### 生命周期

卡牌的静态属性——对局初始化时由服务端设置，对局中不变。

## 代码引用

### PlayerTagThresholdCardTextBuilder.cs — `BuildCardTextInHand()`（行：10）
```csharp
Player controller = entity.GetController();
GAME_TAG tag = (GAME_TAG)entity.GetTag(GAME_TAG.PLAYER_TAG_THRESHOLD_TAG_ID);
int num = (controller != null) ? controller.GetTag(tag) : 0;
int tag2 = entity.GetTag(GAME_TAG.PLAYER_TAG_THRESHOLD_VALUE);
string text = base.BuildCardTextInHand(entity);
int num2 = text.IndexOf('@');
int num3 = text.IndexOf('@', num2 + 1);
if (num2 >= 0 && num3 >= 0)
{
    string text2 = text.Substring(0, num2);
    if (num >= tag2)
    {
        text2 += text.Substring(num3 + 1);
    }
    else
    {
        int length = num3 - num2 - 1;
        text2 += text.Substring(num2 + 1, length);
        text2 = TextUtils.TryFormat(text2, new object[] { tag2 - num });
    }
    text = text2;
}
return text;
```
PLAYER_TAG_THRESHOLD_TAG_ID 的值被强制转换为 `GAME_TAG`，然后作为参数传给 `controller.GetTag()` 查询玩家的对应计数器。整个 `@` 标记解析逻辑用于根据阈值是否达成来切换卡牌描述的显示。基础描述由 `base.BuildCardTextInHand()` 提供，其中包含 `@` 分隔的两种文本变体。

### GAME_TAG.cs — 枚举定义
```csharp
PLAYER_TAG_THRESHOLD_TAG_ID = 1115,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_TAG_THRESHOLD_VALUE | 1116 | 协同：两者共同构成阈值文本系统——TAG_ID 指定检查哪个玩家 tag，VALUE 指定阈值 |
| NUM_HERO_POWER_DAMAGE_THIS_GAME | 1025 | 示例目标 tag：CARD_TAG 中两条记录（50088、63064）的标签值为 1025，表示检查英雄技能伤害次数 |
| NUM_SPELLS_CAST_THIS_GAME | 1780 | 示例目标 tag：cardId 60445 的标签值为 1780 |

## 值语义

**类型**：数值（tag ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 未配置——无阈值检查 |
| >0 | 目标 tag ID——卡牌文本系统检查 controller 上此 tag 的值是否达到阈值 |
