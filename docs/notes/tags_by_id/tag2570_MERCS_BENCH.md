# MERCS_BENCH (2570)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 27 条记录 (CARD_TAG 26 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 26 cards

## 机制

标记佣兵卡牌拥有"板凳"（Bench）被动能力——该佣兵即使不在场上（位于板凳/后备席），仍能提供被动效果。

从 KEYWORD_TEXT 中 `GLOBAL_KEYWORD_BENCH_MERC_TEXT` 的文本内容（"Does something while this Merc is on the bench"）可确认：被此 tag 标记的佣兵在板凳上时会触发某些效果。具体效果内容由 dbf 中与该佣兵关联的其他字段定义，此 tag 本身为布尔标记。

客户端代码不可得，写入由服务端控制。dbf 中 26 张卡牌持有此 tag，值均为 1、全部 `isReferenceTag=1`，全为引用 tag。板凳能力通常为卡牌固有属性——在 dbf 中静态预设，对局中不变化。

服务端如何判断"位于板凳上"并应用此 tag 关联的效果，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：873）
```csharp
// Token: 0x04010B2C RID: 68396
MERCS_BENCH = 2570,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 26 | 26 张卡牌，值均为 1，全部 `isReferenceTag=1` |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_BENCH_MERC` / `GLOBAL_KEYWORD_BENCH_MERC_TEXT`——"Does something while this Merc is on the bench." |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MERCS_EXPLORER | 2510 | 同枚举区域（行 875），同为佣兵模式 tag。两者为相邻定义但分别为"板凳能力"和"阵营"两个独立机制，无代码证据表明直接关联 |
