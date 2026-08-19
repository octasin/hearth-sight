# CANT_BE_SUMMONING_SICK (253)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 标记随从"不受召唤失调（Summoning Sickness）影响"。在炉石中，正常情况下随从在召唤当回合不能攻击（召唤失调），除非拥有冲锋（CHARGE）。携带此 tag 的随从在打出当回合即可攻击，效果类似冲锋但不显示冲锋关键字——推测用于光环/aura 效果赋予的"无召唤失调"能力，与冲锋关键字行为等同但无需显示关键字。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：919）
```csharp
CANT_BE_SUMMONING_SICK = 253,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CHARGE | 197 | 功能等效（推测）——冲锋关键字让随从无视召唤失调，此 tag 从名称推断提供同等效果但不显示关键字 |
| RUSH | 791 | 部分豁免——突袭仅允许攻击随从，此 tag 从名称推断提供完全豁免（也可攻击英雄） |
