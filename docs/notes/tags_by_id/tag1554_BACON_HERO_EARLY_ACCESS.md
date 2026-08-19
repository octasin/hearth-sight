# BACON_HERO_EARLY_ACCESS (1554)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"BACON_HERO_EARLY_ACCESS" 标记酒馆战棋中的英雄是否处于抢先体验（Early Access）状态。"EARLY ACCESS" 暗示这些英雄是战棋通行证持有者或其他特定玩家群体在正式上线前可提前使用的英雄。推测此 tag 配合战棋赛季系统和通行证系统，控制新英雄的解锁时间线。

此 tag 的枚举值 1554 位于 BACON_ 前缀的战棋 tag 组中（1500+ 区段）。客户端无代码引用，dbf 无记录，行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1733）
```csharp
BACON_HERO_EARLY_ACCESS = 1554,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_CAN_BE_DRAFTED | 不详 | 同域——战棋英雄可选标记（推测） |
