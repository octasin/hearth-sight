# TURN_START (8)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
>
> 三无 tag -- 无客户端代码、无 dbf、无字符串。

## 机制

TURN_START 是 tag ID 8，在 GAME_TAG.cs 枚举中紧邻 TIMEOUT(7)，属于回合流程相关 tag 的早期编号段。

从名称推断：此 tag 推测为服务端使用的布尔标记，指示某实体当前是否处于"回合开始"阶段。客户端 4093 个 .cs 文件中无任何 HasTag/GetTag/SetTag/HasCardTag 调用，也无 enum_only 引用--写入和消费完全由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：135）

```csharp
TURN_START,
```

枚举值为 8（隐式递增，前一个枚举 TIMEOUT = 7）。

## dbf 数据

无 dbf 记录。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TIMEOUT | 7 | 枚举中相邻，同为回合流程相关 tag |
| TURN | 20 | 从名称推断，标记回合数与回合开始阶段的对应关系 |
| TURN_TIMER_SLUSH | 9 | 枚举中相邻，同为回合计时相关 tag |

## 值语义

客户端代码不可得，无从确认。从名称推测为布尔型。
