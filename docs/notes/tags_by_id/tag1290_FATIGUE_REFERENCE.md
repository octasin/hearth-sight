# FATIGUE_REFERENCE (1290)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG 1 + KEYWORD_TEXT 1)

## 机制

dbf 中有一条 KEYWORD_TEXT 记录（m_noteDesc: "Fatigue"，m_tooltipInitOrder: 85000），将 FATIGUE_REFERENCE 注册为"疲劳"关键词的文本引用键。CARD_TAG 中仅 1 张卡牌有此 tag（值=1，isReferenceTag=1），推测此 tag 用作引用标记——指向疲劳系统的卡牌。客户端无消费代码，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1395）
```csharp
FATIGUE_REFERENCE = 1290,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | m_name=GLOBAL_KEYWORD_FATIGUE, m_noteDesc="Fatigue" |
| CARD_TAG | 1 | 1 张卡牌，值=1，isReferenceTag=1——用作引用标记（推测） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FATIGUE | 276 | 同机制——疲劳系统本体（推测） |
