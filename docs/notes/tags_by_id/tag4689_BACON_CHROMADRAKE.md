# BACON_CHROMADRAKE (4689)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 17 条记录 (CARD_TAG.json, KEYWORD_TEXT.json)
> `_query_card_tag.py` → 16 cards

## 机制

从名称推断：此 tag 推测为酒馆战棋 Chromadrake（多彩龙/彩龙）关键词标记。Chromadrake 是酒馆战棋中的一种随从关键词。16 张卡牌将此 tag 设为值 1，其中 6 条为 isReferenceTag（引用型 tag，指向另一张卡牌），其余为非引用标记。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：2243）
```csharp
BACON_CHROMADRAKE = 4689,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 16 | 全部值 = 1，涉及 16 张不同卡牌，其中 6 条为 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名：`GLOBAL_KEYWORD_BACON_CHROMADRAKE`，m_noteDesc: "Chromadrake"，tooltip 初始化顺序：93005 |

**注意**：16 条 CARD_TAG 记录中 6 条为 `isReferenceTag`，表示这些卡牌通过引用其他卡牌来获得此 tag。

## 关联 tag

无明确关联 tag。
