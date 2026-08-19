# INVOKE_COUNTER (1366)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"INVOKE_COUNTER" 是迦拉克隆"祈求"（Invoke）机制的计数器。迦拉克隆需要祈求一定次数（通常 4 次）才能升级到终极形态。推测此 tag 挂在 Player 或 Galakrond 英雄实体上，记录当前已祈求的次数——每使用一张祈求卡牌，此计数器 +1；达到阈值后触发迦拉克隆升级。

"INVOKE" 是巨龙降临扩展包中与迦拉克隆绑定的关键词：带有祈求关键词的随从/法术在使用时触发迦拉克隆的英雄技能效果，同时推进升级进度。INVOKE_COUNTER 推测就是追踪这个进度的计数器。

客户端无代码引用，dbf 无记录，行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：317）
```csharp
INVOKE_COUNTER = 1366,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| GALAKROND_HERO_CARD | 1365 | 同域——迦拉克隆英雄牌标记，与 INVOKE_COUNTER 相邻枚举值 |
| EMPOWER | 1263 | 同域——"祈求"关键词本体 |
