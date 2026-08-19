# BATTLEGROUNDS_PREMIUM_EMOTES (1463)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"BATTLEGROUNDS_PREMIUM_EMOTES" 控制酒馆战棋中的高级表情。"PREMIUM" 暗示付费/高级内容——推测此 tag 标记玩家是否拥有/启用了战棋的高级表情包（如通过战棋通行证解锁的特殊表情、动画表情等）。"EMOTES" 明确指向表情系统——在战棋中玩家可以通过表情与其他玩家互动。

此 tag 的枚举值 1463 位于 BATTLEGROUNDS_ 前缀的战棋 tag 组中。客户端无代码引用，dbf 无记录，行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1703）
```csharp
BATTLEGROUNDS_PREMIUM_EMOTES = 1463,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BATTLEGROUNDS_BOARD_SKIN | 不详 | 同域——战棋皮肤类 tag（推测） |
