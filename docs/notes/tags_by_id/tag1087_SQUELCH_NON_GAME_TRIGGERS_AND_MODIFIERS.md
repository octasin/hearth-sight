# SQUELCH_NON_GAME_TRIGGERS_AND_MODIFIERS (1087)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断："SQUELCH"（抑制/静音）+"NON_GAME_TRIGGERS_AND_MODIFIERS"（非游戏触发器和修改器）推测此 tag 用于抑制非对局内的触发效果和数值修改——可能在卡牌浏览、卡组编辑等非对局场景中禁用某些动态效果。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：45）
```csharp
SQUELCH_NON_GAME_TRIGGERS_AND_MODIFIERS = 1087,
```

## 关联 tag

无明确关联 tag。
