# ADJACENT_BUFF (350)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 16 条记录 (CARD_TAG 16)
> `_query_card_tag.py` → 16 cards

## 机制

从名称推断：ADJACENT_BUFF（相邻 buff）推测定义实体的增益效果是否作用于相邻随从。当实体带有此 tag 时，其战斗属性增益以"相邻"方式分配——作用于其左右两侧的随从，而非全体或自身。

16 张卡牌在 CARD_TAG 中携带此 tag，值均为 1。全部 16 条标记了 `isPowerKeywordTag`——说明这些卡牌的相邻 buff 在 Power 脚本层面有关键词级别的处理。

客户端代码不可得——4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。相邻判定和 buff 分配均由服务端执行。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：965）
```csharp
ADJACENT_BUFF = 350,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 16 | 全部值为 1，布尔型；isReferenceTag=0；isPowerKeywordTag=16（100%） |

## 关联 tag

无明确关联 tag。
