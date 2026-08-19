# GALAKROND_IN_PLAY (1194)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断："GALAKROND_IN_PLAY"（迦拉克隆在场）是一个布尔标记，表示迦拉克隆随从或英雄牌正在对局中。推测服务端在迦拉克隆被打出或召唤时设置此 tag，客户端用它来判断是否显示迦拉克隆相关的特殊 UI/动画/语音。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1601）
```csharp
GALAKROND_IN_PLAY = 1194,
```

## 关联 tag

无明确关联 tag。
