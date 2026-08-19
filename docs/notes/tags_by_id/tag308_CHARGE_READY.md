# CHARGE_READY (308)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，CHARGE_READY 可能与冲锋（Charge）机制的"就绪"状态有关。GAME_TAG.cs 中附近有 `STEALTH_READY = 307`（潜行就绪），两个 "READY" tag 连续排列，推测属于同一类"能力就绪"状态标记系统——标记某个能力是否处于"可以使用"的状态。该系统的完整范围（是否还有 WINDFURY_READY、DIVINE_SHIELD_READY 等）在客户端代码中无法确认。

具体行为无法从客户端代码验证——4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用，CARD_TAG.json 和 dbf 中均无记录。可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：785）
```csharp
STEALTH_READY = 307,
CHARGE_READY,
```
枚举值隐式递增，`CHARGE_READY = 308`。两者连续排列暗示同属一个状态标记系统。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STEALTH_READY | 307 | GAME_TAG.cs 中相邻定义，推测属于同一"能力就绪"状态标记系统 |
| CHARGE | — | 推测：从名称推断，CHARGE_READY 标记冲锋能力的就绪状态。注意 CHARGE 的 tag ID 与 308 可能相差很大，关联纯属名称推断 |

注意：关联 tag 关系完全是推测，无代码或数据证据支撑。
