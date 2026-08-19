# PLAYER_TAG_THRESHOLD_VALUE (1116)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 12 records (CARD_TAG.json) | `_query_card_tag.py` → 12 cards

## 机制

PLAYER_TAG_THRESHOLD_VALUE 是 PlayerTagThresholdCardTextBuilder 卡牌文本构建系统的参数 tag。它定义阈值数值——当玩家计数器的值达到此阈值时，卡牌描述文本发生切换。

该 tag 与 PLAYER_TAG_THRESHOLD_TAG_ID (1115) 协同工作：

1. PLAYER_TAG_THRESHOLD_TAG_ID 指定检查哪个玩家计数器
2. PLAYER_TAG_THRESHOLD_VALUE 指定阈值
3. 卡牌描述中使用 `@` 标记分隔两种文本：
   - `前缀文本@未达成文本@达成后文本`
4. 若 `玩家计数器值 >= 阈值`：显示"达成后文本"
5. 若 `玩家计数器值 < 阈值`：显示"未达成文本"，其中 `{0}` 占位符填入 `阈值 - 当前值`（剩余的进度数）

CARD_TAG 中有 12 条记录，阈值范围为 2-20（最小 2，最大 20，常见值为 5/10/15）。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 12 条记录，每条记录的 tagValue 即为阈值数值。

### 生命周期

卡牌的静态属性——对局初始化时由服务端设置，对局中不变。

## 代码引用

### PlayerTagThresholdCardTextBuilder.cs — `BuildCardTextInHand()`（行：12）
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
`tag2`（即 PLAYER_TAG_THRESHOLD_VALUE 的值）作为阈值与控制器计数（`num`）比较。若未达标，差值 `tag2 - num` 作为格式化参数填入文本，显示给玩家。

### GAME_TAG.cs — 枚举定义
```csharp
PLAYER_TAG_THRESHOLD_VALUE = 1116,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_TAG_THRESHOLD_TAG_ID | 1115 | 协同：两者共同构成阈值文本系统——TAG_ID 指定检查哪个玩家 tag，VALUE 指定阈值数值 |

## 值语义

**类型**：数值（阈值）

| 值 | 含义 |
|----|------|
| 0 | 无阈值——不触发条件文本切换 |
| >0 | 阈值数值——玩家计数器需 ≥ 此值才显示达成后的文本 |
