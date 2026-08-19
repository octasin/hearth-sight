# CANT_DRAW (232)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：此 tag 推测控制实体是否能抽牌（CANT_DRAW = "不能抽牌"）。当值为 1 时，推测阻止该玩家或实体执行抽牌动作。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用。所有消费逻辑推测在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：883）

```csharp
CANT_DRAW = 232,
```

与 `CANT_PLAY = 231` 相邻，两者命名风格一致（CANT_* 前缀），推测同属限制玩家行动的系统。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_PLAY | 231 | GAME_TAG.cs 中相邻枚举（231/232），命名同为 CANT_* 前缀，推测同属玩家行动限制系统 |

## 值语义

客户端无数据可供确认。从名称推断为布尔标记——值为 1 时禁止抽牌。
