# ENTITY_TAG_THRESHOLD_TAG_ID (2459)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 22 records (CARD_TAG.json) | `_query_card_tag.py` → 22 cards
> 🔵 客户端可验证

## 机制

ENTITY_TAG_THRESHOLD_TAG_ID 是指定"阈值比较目标 tag"的间接引用 tag。它本身不直接被判定——它的值是一个 GAME_TAG 枚举值，告诉 `EntityTagThresholdCardTextBuilder` 应该用哪个 tag 与 `ENTITY_TAG_THRESHOLD_VALUE` 做比较，以决定卡牌文本显示哪个版本。

具体流程：`EntityTagThresholdCardTextBuilder.BuildCardTextInHand()` 工作时：
1. 读取 `ENTITY_TAG_THRESHOLD_TAG_ID` 的值（一个整数，对应某个 GAME_TAG 枚举成员）
2. 将这个值强制转换为 `GAME_TAG`，然后读取实体上对应 tag 的实际值
3. 将步骤 2 的值与 `ENTITY_TAG_THRESHOLD_VALUE` 比较
4. 如果实体上的目标 tag 值 >= 阈值，显示 `@...@` 之间的文本（后半段）；否则显示 `@...@` 之前的文本（前半段）

这是一种模板化的条件文本机制：卡牌通过 dbf 配置哪对 tag 控制文本切换，而非每种条件硬编码一个新的 CardTextBuilder 子类。

### 值的来源

22 张卡牌在 `CARD_TAG.json` 中配置了 `ENTITY_TAG_THRESHOLD_TAG_ID = 2`。值 2 对应 GAME_TAG 枚举成员 `TAG_SCRIPT_DATA_NUM_1`（见 `GAME_TAG.cs`：`TAG_SCRIPT_DATA_NUM_1 = 2`）。这意味着这 22 张卡牌使用 `TAG_SCRIPT_DATA_NUM_1` 作为阈值比较的源 tag。

### 生命周期

对局开始前由服务端根据 dbf 写入，对局中不变。客户端在构建卡牌描述文本时读取此 tag 以确定显示策略。

## 代码引用

### EntityTagThresholdCardTextBuilder.cs — `BuildCardTextInHand()`（行：9）

```csharp
public override string BuildCardTextInHand(Entity entity)
{
    GAME_TAG tag = (GAME_TAG)entity.GetTag(
        GAME_TAG.ENTITY_TAG_THRESHOLD_TAG_ID);
    int tag2 = entity.GetTag(tag);
    int tag3 = entity.GetTag(GAME_TAG.ENTITY_TAG_THRESHOLD_VALUE);
    string text = base.BuildCardTextInHand(entity);
    int num = text.IndexOf('@');
    int num2 = text.IndexOf('@', num + 1);
    if (num >= 0 && num2 >= 0)
    {
        string text2 = text.Substring(0, num);
        if (tag2 >= tag3)
        {
            text2 += text.Substring(num2 + 1);
        }
        else
        {
            int length = num2 - num - 1;
            text2 += text.Substring(num + 1, length);
        }
```

完整的阈值文本构建逻辑：

1. **获取目标 tag**：`(GAME_TAG)entity.GetTag(ENTITY_TAG_THRESHOLD_TAG_ID)` — 将 tag 值强转为 GAME_TAG 枚举，得到要比较的目标 tag（如 TAG_SCRIPT_DATA_NUM_1 = 2）。
2. **读取目标 tag 值**：`entity.GetTag(tag)` — 读取实体上目标 tag 的实际数值。
3. **读取阈值**：`entity.GetTag(ENTITY_TAG_THRESHOLD_VALUE)` — 读取阈值参考值。
4. **解析模板文本**：卡牌文本中包含 `@...@` 分隔符，`@` 之前是"不满足阈值时"的文本，`@...@` 之间是分割点，`@` 之后是"满足阈值时"的文本。
5. **条件显示**：如果目标 tag 值 >= 阈值，显示 `@` 之后的内容；否则显示 `@` 之前的内容。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENTITY_TAG_THRESHOLD_VALUE | 2460 | 阈值比较的参考值——与目标 tag 的值做比较 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 22 张卡牌中 THRESHOLD_TAG_ID 的值指向此 tag——即此 tag 的实际值被用作阈值比较的源 |

## 值语义

**类型**：数值（GAME_TAG 枚举引用）

| 值 | 含义 |
|----|------|
| 2 (TAG_SCRIPT_DATA_NUM_1) | 使用 TAG_SCRIPT_DATA_NUM_1 的值与 ENTITY_TAG_THRESHOLD_VALUE 比较 |
| 其他枚举值 | 使用对应 GAME_TAG 的值进行阈值比较 |

## dbf

- **CARD_TAG.json**：22 条记录，全部值为 2（指向 TAG_SCRIPT_DATA_NUM_1）。无其他 dbf 来源。
