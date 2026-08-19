# DISCOVER_STUDIES_VISUAL (1650)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 18 条记录 (CARD_TAG)
> `_query_card_tag.py` → 18 cards

## 机制

从名称推断：此 tag 是"发现（Discover）"类卡牌的视觉标记——推测用于标识"研习"（Studies）系列卡牌，使发现效果显示特定的视觉特效。18 张卡牌在 dbf 中静态配置此 tag，全部值为 1（布尔标记）。

客户端代码不可得，具体视觉效果由服务端控制或通过其他机制触发。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1025）
```csharp
DISCOVER_STUDIES_VISUAL = 1650,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 18 | 全部 18 条记录值为 1（布尔标记），isReferenceTag=0 |

## 关联 tag

无明确关联 tag。
