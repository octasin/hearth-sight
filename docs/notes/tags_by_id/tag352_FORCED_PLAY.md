# FORCED_PLAY (352)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> `_query_card_tag.py` → 0 cards

> **三无 tag**：无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：FORCED_PLAY（强制打出）推测为标记一张卡牌必须被打出。典型场景推测为冒险模式关卡或教程引导中强制玩家打出特定卡牌。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1125）
```csharp
FORCED_PLAY = 352,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| AI_MUST_PLAY | 367 | 推测同族——FORCED_PLAY 可能面向通用场景，AI_MUST_PLAY 面向 AI 对手 |
