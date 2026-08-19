# BACON_MANEUVER (4605)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json)
> `_query_card_tag.py` → 0 cards

## 机制

从名称推断：此 tag 推测为酒馆战棋 Maneuver（机动/调遣）关键词标记。客户端代码不可得，写入由服务端控制。

KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Provoke"，关键词文本键为 `GLOBAL_KEYWORD_PROVOKE` -- 与 tag 名称 BACON_MANEUVER 不一致。推测此 KEYWORD_TEXT 记录可能为该 tag 在游戏内关联了 Provoke（挑衅）相关的文本系统，或数据中存在交叉引用。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：2237）
```csharp
BACON_MANEUVER = 4605,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | m_noteDesc: "Provoke"，文本键 `GLOBAL_KEYWORD_PROVOKE` / `GLOBAL_KEYWORD_PROVOKE_TEXT`，tooltip 初始化顺序 94002 |
| CARD_TAG | 0 | 此 tag 不在任何卡牌的 CARD_TAG 中 |

## 关联 tag

无明确关联 tag。
