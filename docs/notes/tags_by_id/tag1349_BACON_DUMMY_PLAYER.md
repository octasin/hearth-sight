# BACON_DUMMY_PLAYER (1349)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"BACON_DUMMY_PLAYER" 可能与酒馆战棋（Bacon = Battlegrounds 的内部代号）中的虚拟玩家有关。"DUMMY_PLAYER" 暗示这是一个占位/虚拟玩家实体——推测用于战棋对局中占位或填充空位，如不足 8 名玩家时的填充物、或用于测试/调试的假玩家。

此 tag 的枚举值 1349 位于 1300+ 区段（酒馆战棋相关 tag 密集区，如 BACON_NUM_MULLIGAN_REFRESHES 等）。客户端无代码引用，dbf 无记录，行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：145）
```csharp
BACON_DUMMY_PLAYER = 1349,
```

## 关联 tag

无明确关联 tag。推测与 BACON_ 前缀的战棋 tag 组有关联。
