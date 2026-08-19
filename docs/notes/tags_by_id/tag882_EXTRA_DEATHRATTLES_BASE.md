# EXTRA_DEATHRATTLES_BASE (882)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 1 card

## 机制

从名称推断，EXTRA_DEATHRATTLES_BASE（额外亡语基数）用于控制亡语触发次数的基础加成值。与 `EXTRA_MINION_DEATHRATTLES_BASE` 和 `EXTRA_DEATHRATTLES_ADDITIONAL` 一起组成亡语倍增系统——推测三者加算后得到亡语的额外触发总次数。

CARD_TAG 中仅 1 条记录（cardId 84229，value=1），说明此 tag 绝大多数情况下由服务端运行时写入而非 dbf 静态配置。客户端代码中未找到 HasTag/GetTag/SetTag 调用，写入和核心逻辑由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：273）
```csharp
EXTRA_DEATHRATTLES_BASE = 882,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId=84229, value=1；isReferenceTag=0, isPowerKeywordTag=0 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXTRA_MINION_DEATHRATTLES_BASE | 371 | 同一系统——特定随从的额外亡语基数 |
| EXTRA_DEATHRATTLES_ADDITIONAL | 1131 | 同一系统——额外亡语的附加加成 |
| EXTRA_BATTLECRIES_BASE | 411 | 功能对应的战吼版本——额外战吼触发基数 |
