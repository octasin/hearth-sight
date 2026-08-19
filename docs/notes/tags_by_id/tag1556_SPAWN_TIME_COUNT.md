# SPAWN_TIME_COUNT (1556)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 记录一个随从（或衍生效果）在一场对局中被召唤或触发的次数。客户端在两处 UI 组件中读取此值用于显示：

1. **大卡附魔面板**（`BigCardEnchantmentPanel`）：在展示卡牌相关附魔效果时，读取 `Mathf.Max(tag, 1)` 作为倍数显示——即使 tag 为 0 也显示为 1x（至少一次），>1 时显示对应的倍数。
2. **附魔横幅**（`EnchantmentBanner`）：在展示卡牌附魔列表时，对重复出现的附魔效果去重——相同的 cardId+描述合并显示，将 tag 值作为计数倍率。

从名称和用途推断，该 tag 是一个计数器（而非布尔开关），记录一个效果被多次触发的累积次数。写入方未在客户端代码中暴露，推测由服务端在每次效果触发时递增。

## 代码引用

### BigCardEnchantmentPanel.cs — 附魔面板显示（行：114-117）

```csharp
this.m_HeaderText.Text = this.m_enchantment.GetName();
this.m_header = this.m_enchantment.GetName();
this.SetMultiplier(Mathf.Max(this.m_enchantment.GetTag(GAME_TAG.SPAWN_TIME_COUNT), 1));
this.m_BodyText.Text = this.m_enchantment.GetCardTextInHand();
```

读取 tag 值作为倍数显示——`Mathf.Max(value, 1)` 保证最小显示为 1x。

### EnchantmentBanner.cs — 附魔横幅去重（行：86-98）

```csharp
HashSet<Tuple<string, string>> hashSet = new HashSet<Tuple<string, string>>();
foreach (Entity entity3 in entity.GetDisplayedEnchantments(false))
{
    Tuple<string, string> tuple = new Tuple<string, string>(entity3.GetCardId(), entity3.GetCardTextInHand());
    if (!hashSet.Contains(tuple))
    {
        hashSet.Add(tuple);
    }
    else
    {
        uint amount = (uint)Mathf.Max(entity3.GetTag(GAME_TAG.SPAWN_TIME_COUNT), 1);
        this.m_uniqueEnchantmentLookup[tuple].IncrementEnchantmentMultiplier(amount);
    }
}
```

对重复附魔去重合并：相同 cardId+描述的附魔不重复显示，而是通过 tag 值累加计数倍率。`Mathf.Max(value, 1)` 保证即使 tag 为 0，也至少按 1 处理。

### GAME_TAG.cs — 枚举定义（行：457）

```csharp
SPAWN_TIME_COUNT = 1556,
```

## 关联 tag

无明确关联 tag——此 tag 在附魔展示系统中独立使用，不与其他 tag 联动。

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 无额外计数（UI 显示为 1x） |
| N（>0） | 效果触发了 N 次（UI 显示为 Nx） |

dbf 无记录——纯运行时 tag，设置在附魔实体（enchantment entity）上。推测由服务端在附魔实体生成时初始化（值可能从 0 开始），每次效果触发时递增。`Mathf.Max(value, 1)` 保证即使值为 0 也显示 1x（首次触发的默认行为）。
