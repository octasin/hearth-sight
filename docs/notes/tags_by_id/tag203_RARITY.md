# RARITY (203)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 12051 records | `_query_card_tag.py` → 11537 cards

## 机制

RARITY 是卡牌的稀有度标记，值为 `TAG_RARITY` 枚举。决定卡牌的稀有度等级（普通、稀有、史诗、传说），影响卡牌边框颜色/动画、分解/合成奥术之尘数量、开包概率等游戏经济系统。

`EntityDef.GetRarity()` 是唯一的消费代码——将 RARITY tag 值转为 `TAG_RARITY` 枚举返回。此方法被广泛用于卡牌展示（传说龙边框、史诗紫色宝石等视觉效果）、收藏系统、奥术之尘计算等场景（推测——这些消费方调用 GetRarity 而非直接读 tag）。

### 值的来源

值由 dbf 静态配置（11537 条 CARD_TAG 记录）。RARITY 为卡牌固有属性，对局中不变。

### 生命周期

卡牌创建时从 dbf 读取初始值（静态），对局中不变——稀有度是卡牌的永久属性。

## 代码引用

### EntityDef.cs — `GetRarity()`（行：75）

```csharp
public TAG_RARITY GetRarity()
{
    return (TAG_RARITY)base.GetTag(GAME_TAG.RARITY);
}
```

唯一的消费代码。将 RARITY tag 值转为 `TAG_RARITY` 枚举，供所有需要稀有度信息的系统调用。

### Tags.cs — switch 分支（行：54）

```csharp
case GAME_TAG.RARITY:
    goto IL_195;
```

在 tag 处理 switch 中跳转到 IL_195 进行专门处理。具体处理逻辑在 IL 级别。

### GameDbfIndex.cs — 硬编码示例卡牌（行：1027）

```csharp
dictionary.Add(GAME_TAG.RARITY, 4);
```

硬编码示例卡牌中 RARITY 设为 4（EPIC）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 11537 | 大部分可收集卡牌 |
| SUBSET_RULE | 514 | 稀有度过滤子集规则 |

CARD_TAG 中 RARITY 值对应 `TAG_RARITY` 枚举：

| 值 | TAG_RARITY | 典型含义 |
|----|-----------|---------|
| 1 | COMMON | 普通（白色） |
| 2 | FREE | 免费/基础（无宝石） |
| 3 | RARE | 稀有（蓝色） |
| 4 | EPIC | 史诗（紫色） |
| 5 | LEGENDARY | 传说（橙色） |
| 0 | INVALID | 无效/未设置 |

具体值分布通过 `_query_card_tag.py 203 --all` 获取。

## 值语义

**类型**：枚举（TAG_RARITY）

| 值 | TAG_RARITY | 来源 |
|----|-----------|------|
| 0 | INVALID | TAG_RARITY.cs |
| 1 | COMMON | TAG_RARITY.cs |
| 2 | FREE | TAG_RARITY.cs |
| 3 | RARE | TAG_RARITY.cs |
| 4 | EPIC | TAG_RARITY.cs |
| 5 | LEGENDARY | TAG_RARITY.cs |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTYPE | 202 | Tags.cs 同一 switch 中相邻；GameDbfIndex 中并列配置 |
| CLASS | 199 | GameDbfIndex 中并列配置 |
| CARD_SET | 183 | GameDbfIndex 中并列配置 |
| FACTION | 201 | GameDbfIndex 中并列配置 |
| STATE | 204 | Tags.cs 中紧随 RARITY 后的 case |
