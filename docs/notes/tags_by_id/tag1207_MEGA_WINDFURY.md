# MEGA_WINDFURY (1207)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 7 条记录 (CARD_TAG, KEYWORD_TEXT) | `_query_card_tag.py` → 6 cards

## 机制

从名称和 dbf 数据推断：MEGA_WINDFURY（超级风怒）是一种随从关键词，表示随从一回合可以攻击四次。6 张卡牌的 CARD_TAG 值均为 1（布尔型标记），且全部 6 条记录为 isReferenceTag=1——说明这是一个引用型 tag，标记卡牌"具有超级风怒能力"。KEYWORD_TEXT 中对应关键词 `GLOBAL_KEYWORD_MEGAWINDFURY`，tooltip 顺序 44000（低于 WINDFURY 的权重），说明这是风怒的升级版关键词。

推测：在游戏中，MEGA_WINDFURY 的实际效果（攻击次数=4）由服务端计算，客户端通过此 tag 判断是否显示超级风怒的视觉特效（如多重风怒的龙卷风图标叠加）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：957）
```csharp
MEGA_WINDFURY = 1207,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 6 | 全部值为 1（布尔型引用标记）；isReferenceTag 全为 1；一条记录 isPowerKeywordTag=1 |
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_MEGAWINDFURY`，文本键 `GLOBAL_KEYWORD_MEGAWINDFURY_TEXT`，tooltip 顺序 44000 |

**值分布**：`{1: 6}` — 纯布尔型标记。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| WINDFURY | - | 同系列关键词——WINDFURY 攻击 2 次，MEGA_WINDFURY 攻击 4 次（推测） |

无其他明确关联 tag（未在 index 中找到 WINDFURY 的精确 ID）。
