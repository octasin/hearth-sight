# SKIP_MULLIGAN (1561)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

此 tag 标记一场对局是否跳过起手换牌（Mulligan）阶段。客户端在 `GameEntity.ShouldSkipMulligan()` 中检查 GameEntity 上的此 tag——若为 true，则跳过换牌阶段直接进入对局。`ShouldDoAlternateMulliganIntro()` 方法直接调用 `ShouldSkipMulligan()`，两者行为一致。

dbf 中有 2 条 CARD_TAG 记录（cardId 79358, 79373），且均标记为 `isPowerKeywordTag`——说明这是通过 power 关键词系统从卡牌效果中设置的 tag。推测某些特殊的酒馆战棋或冒险模式 Boss 卡牌通过机制设置此 tag 来跳过换牌。

写入方未在客户端代码中暴露，推测由服务端在创建 GameEntity 时根据规则设置（可能是 power 脚本在游戏开始时写入）。

## 代码引用

### GameEntity.cs — `ShouldSkipMulligan()`（行：1210-1213）

```csharp
private bool ShouldSkipMulligan()
{
    return base.HasTag(GAME_TAG.SKIP_MULLIGAN);
}
```

直接检查 GameEntity 上的 tag 值。

### GameEntity.cs — `ShouldDoAlternateMulliganIntro()`（行：1216-1219）

```csharp
public virtual bool ShouldDoAlternateMulliganIntro()
{
    return this.ShouldSkipMulligan();
}
```

`ShouldDoAlternateMulliganIntro()` 直接委托到 `ShouldSkipMulligan()`——当前实现中"替代换牌开场"就是"跳过换牌"。方法为 `virtual`，派生类可覆写以实现真正的替代逻辑（当前版本未发现覆写实例）。

### GAME_TAG.cs — 枚举定义（行：65）

```csharp
SKIP_MULLIGAN = 1561,
```

## 关联 tag

无明确关联 tag——此 tag 在 `ShouldSkipMulligan()` 中独立检查，不与其他 tag 联动。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常进入换牌阶段 |
| 1 | 跳过换牌阶段，直接开始对局 |

**dbf**：2 条 CARD_TAG 记录（cardId 79358, 79373），值均为 1，均为 `isPowerKeywordTag`。说明此 tag 在 power 系统中作为关键词使用，可通过 power 脚本语法设置，与特定卡牌/Boss 关联。
