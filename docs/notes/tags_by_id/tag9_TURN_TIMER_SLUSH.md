# TURN_TIMER_SLUSH (9)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
>
> 三无 tag -- 无客户端代码、无 dbf、无字符串。

## 机制

回合计时器的缓冲/容差时间。从名称推断："Slush" 在游戏开发术语中指在硬性截止时间之外额外给予的宽容窗口，用于容忍网络延迟和客户端响应滞后，避免玩家因瞬时延迟而被强制结束回合。

该 tag 推测存储回合正式超时后可额外容忍的缓冲时间量。计时系统在判定回合结束时参考此值，在 TIMEOUT 上限基础上给予额外宽容时间。

客户端 4093 个 .cs 文件中无任何 HasTag/GetTag/SetTag 调用，也无 enum_only 引用 -- 写入和消费完全由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：137）

```csharp
TURN_TIMER_SLUSH,
```

枚举值为 9（隐式递增，前一个枚举 TURN_START = 8）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TIMEOUT | 7 | 同属回合计时体系，TIMEOUT 为回合时间硬上限 |
| TURN_START | 8 | 枚举中相邻，同为回合流程相关 tag；TURN_START 标记回合开始时刻 |

## 值语义

客户端代码不可得，无从确认。从名称推测为数值型（秒数）。
