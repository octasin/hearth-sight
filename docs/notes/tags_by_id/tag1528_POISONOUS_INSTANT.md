# POISONOUS_INSTANT (1528)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"POISONOUS_INSTANT" 与剧毒（Poisonous）机制的即时生效变体有关。"INSTANT" 暗示立即触发而非依赖于造成伤害——标准剧毒是"消灭任何受此随从伤害的随从"，而 POISONOUS_INSTANT 推测是"立即消灭目标随从"的剧毒变体（不需要实际造成伤害即触发）。

此 tag 的枚举值 1528 位于 1500+ 区段。客户端无代码引用，dbf 无记录，行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1359）
```csharp
POISONOUS_INSTANT = 1528,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| POISONOUS | 251 | 同机制——剧毒关键词本体 |
