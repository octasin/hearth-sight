# DEFINING_ENCHANTMENT (469)

## 机制

定义性附魔——标记一个附魔（enchantment）实体为"定义性"的，即此附魔的解释文本应当替代默认关键字面板展示在 tooltip 中。用于附魔型 buff 的 tooltip 解释——当玩家鼠标悬停在带有此附魔的实体上时，tooltip 显示的是附魔的名称和描述，而非通用的关键字面板。

### TooltipPanelManager 中的使用

当构建实体 tooltip 时，`TooltipPanelManager` 遍历该实体的所有附着（attachments），查找带有 DEFINING_ENCHANTMENT 的附魔实体。若找到：
1. 显示该附魔的名称（`entity4.GetName()`）
2. 显示该附魔的描述文本（`entity4.GetCardTextInHand()`）
3. 跳过默认的关键字面板（`SetupKeywordPanel`）

这确保了诸如"圣盾"、"复生"等通过附魔赋予的能力，在 tooltip 中展示的是具体附魔效果说明而非通用关键字描述。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 21 条记录，值多样——多数为附魔实体的 entity ID（引用），少量为 1（布尔标记）。值为 entity ID 时表示"定义此 buff 的附魔实体是 X"。

### 生命周期

- 对局开始：从 dbf 初始化在附魔实体上
- 客户端 tooltip 构建：TooltipPanelManager 检查附魔是否有此标记
- 对局中：不变

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
DEFINING_ENCHANTMENT = 469,
```

### TooltipPanelManager.cs — tooltip 构建时查找定义性附魔
```csharp
foreach (Entity entity4 in entity3.GetAttachments())
{
    if (entity4.HasTag(GAME_TAG.DEFINING_ENCHANTMENT))
    {
        string name2 = entity4.GetName();
        string description2 = UberText.RemoveMarkupAndCollapseWhitespaces(
            entity4.GetCardTextInHand(), true, true, false);
        this.SetupTooltipPanel(name2, description2);
        return true;
    }
}
this.SetupKeywordPanel(tag);
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 脚本数据——附魔效果可能引用脚本数据 |
| CREATOR | 61 | 创建者——附魔创建者关系 |

## 值语义

**类型**：引用 / 布尔

| 值 | 含义 |
|----|------|
| 0 | 普通附魔——使用默认关键字 tooltip |
| 1 | 定义性附魔——布尔标记形式 |
| N | 定义此附魔的 entity ID 引用 |

dbf 中 21 条记录，distinct values: [1, 38475, 41420, 43420, 45724, 46706, 48757, 51042, 73732, 86092, 98389, 101422, 102549, 102564, 102614, 106486, 111584, 113569, 118481, 119841]。

## 未确认汇总

无。TooltipPanelManager.cs 完整描述了消费端 tooltip 构建逻辑。
