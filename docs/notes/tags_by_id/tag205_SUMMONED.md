# SUMMONED (205)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 2 cards

## 机制

从名称推断：此 tag 推测标记**随从是否已被召唤**（与"打出"play 区分——召唤包括从手牌打出、战吼召唤、亡语召唤等所有入场方式）。2 张卡牌在 CARD_TAG 中设置了此 tag（值=1），且均为 `isPowerKeywordTag`（power 关键词 tag），推测由 power 脚本在随从被召唤时写入。

客户端代码不可得，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：947）
```csharp
SUMMONED = 205,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | 全部值=1，2 张不同卡牌（cardId: 70068, 536），均为 isPowerKeywordTag |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_TURNS_IN_PLAY | — | 相邻枚举值（行 943），同为随从在场状态系列 |
| ENRAGED | 212 | 相邻枚举值（行 949），同为随从状态标记 |
