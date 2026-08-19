# ZOMBEAST (823)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 () | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断：ZOMBEAST（僵尸兽）推测与猎人英雄卡牌"死亡猎手雷克萨"的英雄技能相关——该技能可以缝合两只野兽创建自定义僵尸兽随从。此 tag 可能用于标记通过该机制创建的随从实体。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
ZOMBEAST = 823,
```

## 关联 tag

从名称和游戏机制推断的潜在关联：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CUSTOM_SPAWN_TIME_DURATION | — | 推测僵尸兽的创建可能涉及自定义生成时间参数（从命名模式推断） |

其他关联无法从客户端代码确认。
