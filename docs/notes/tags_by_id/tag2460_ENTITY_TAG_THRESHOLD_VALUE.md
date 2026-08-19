# ENTITY_TAG_THRESHOLD_VALUE (2460)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 22 records (CARD_TAG.json) | `_query_card_tag.py` → 22 cards
> 🔵 客户端可验证

## 机制

ENTITY_TAG_THRESHOLD_VALUE 是 `EntityTagThresholdCardTextBuilder` 条件文本系统的**阈值参考值**。它与 `ENTITY_TAG_THRESHOLD_TAG_ID` 配对工作：THRESHOLD_TAG_ID 指定用哪个 GAME_TAG 的值做比较源，THRESHOLD_VALUE 指定判断阈值。

当实体上目标 tag 的实际值 >= THRESHOLD_VALUE 时，卡牌文本显示 `@...@` 之后的文本；否则显示 `@` 之前的文本。详见 tag2459 的文档中 `BuildCardTextInHand()` 的代码流程。

### 值的来源

22 张卡牌在 `CARD_TAG.json` 中配置了此 tag，值各不相同（2-9），表示不同的阈值条件：
- 值 3：最常见的阈值（11 张卡牌）
- 值 5：4 张
- 值 4 和 8：各 2 张
- 值 2、7、9：各 1 张

每张卡牌的阈值决定了其条件文本在何种情况下切换显示。

### 生命周期

对局开始前由服务端根据 dbf 写入，对局中不变。客户端在构建卡牌描述文本时读取此 tag 作为比较阈值。

## 代码引用

### EntityTagThresholdCardTextBuilder.cs — `BuildCardTextInHand()`（行：11）

```csharp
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

阈值比较逻辑：`tag2`（目标 tag 的实际值）与 `tag3`（THRESHOLD_VALUE）做 `>=` 比较。满足时显示 `@` 之后的文本，不满足时显示 `@` 之前的文本。详见 tag2459 文档的完整流程解析。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENTITY_TAG_THRESHOLD_TAG_ID | 2459 | 指定阈值比较的源 tag——与 THRESHOLD_VALUE 配对形成完整的条件文本判定 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | THRESHOLD_TAG_ID 指向的目标 tag（22 张卡全部指向此 tag）——其实际值与 THRESHOLD_VALUE 比较 |

## 值语义

**类型**：数值（阈值）

| 值 | 含义 |
|----|------|
| 2-9 | 阈值——目标 tag 值 >= 此值时显示 `@` 之后的文本 |

## dbf

- **CARD_TAG.json**：22 条记录，值分布为 3(11张)、5(4张)、4(2张)、8(2张)、2(1张)、7(1张)、9(1张)。不同卡牌有不同的阈值条件。无其他 dbf 来源。
