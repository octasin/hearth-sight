# ALLIED (2388)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 12 条记录 (CARD_TAG 11 + KEYWORD_TEXT 1)
> `_query_card_tag.py` → 11 cards

## 机制

ALLIED（"同盟"）是炉石的关键词机制。从名称和 dbf 数据推断：具有 ALLIED 的卡牌可能与特定阵营或种族的协同效果相关——当场上存在同盟单位时触发额外效果。也可能是某特定扩展包（如"贫瘠之地的锤炼"）的阵营关键词。

dbf 数据显示 11 张卡牌在 CARD_TAG 中配置了此 tag（全部 value=1，布尔型关键词），11 条全部为 isReferenceTag（100%），无一为 isPowerKeywordTag——说明此 tag 始终通过引用关联获得。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_ALLIED`。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。同盟效果的触发条件判定由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：865）

```csharp
ALLIED = 2388,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 11 | 全部 value=1（布尔型关键词）；11 条全部为 isReferenceTag（100%），0 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_ALLIED`，本地化文本键 `GLOBAL_KEYWORD_ALLIED_TEXT`，备注 "Allied"，tooltip 初始化顺序 120000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ALLIANCE | 2279 | GAME_TAG.cs 中枚举定义在附近的佣兵模式阵营 tag——ALLIED 与 ALLIANCE 命名相似但为不同 tag |
