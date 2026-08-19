# ALONE_RANGER (3258)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：ALONE_RANGER 可能是一个标记，表示某个随从处于"孤胆游侠"状态——单独在场时获得某种增益效果。推测与 Battlegrounds 模式有关（"Ranger"命名风格类似 Battlegrounds 子类型标记）。

客户端代码不可得，写入由服务端控制。无 dbf 记录，可能为纯运行时 tag，由服务端 power 脚本在条件满足时动态设置。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1989）
```csharp
ALONE_RANGER = 3258,
```

## 关联 tag

无明确关联 tag。
