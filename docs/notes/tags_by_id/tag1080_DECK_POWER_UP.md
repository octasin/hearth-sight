# DECK_POWER_UP (1080)

> **Tier 1** 🟡 部分可见 | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

DECK_POWER_UP 出现在 Player.cs 的 tag 比较链中（与 SPELLS_CAST_TWICE 并列），属于特殊效果标记。从代码位置来看，在 Player 的 tag 处理中作为分支判断条件：如果 tag 不等于 DECK_POWER_UP 也不等于 SPELLS_CAST_TWICE，则直接返回（跳过后续处理）。由此推测，DECK_POWER_UP 和 SPELLS_CAST_TWICE 共享同一 OnTagChanged 处理分支——进入该分支后会获取英雄卡牌（`this.GetHeroCard()`），但具体效果逻辑在代码上下文之外，无法确认。

仅 enum_only 引用，无 HasTag/GetTag/SetTag 消费代码，无法从客户端进一步推断值类型和详细触发条件。写入由服务端控制。dbf 无记录，说明此 tag 为纯运行时 tag（不由卡牌静态数据配置）。

## 代码引用

### Player.cs — `OnTagChanged` 相关（行：1310）

```csharp
            }
            else if (tag <= GAME_TAG.SPELLS_CAST_TWICE)
            {
                if (tag != GAME_TAG.DECK_POWER_UP)
                {
                    if (tag != GAME_TAG.SPELLS_CAST_TWICE)
                    {
                        return;
                    }
                    Card heroCard7 = this.GetHeroCard();
```

在 Player 的 tag 变化回调中，DECK_POWER_UP 与 SPELLS_CAST_TWICE 处于同一比较层级。当 tag 等于这两个之一时，流程不会 return，而是继续执行后续处理（获取英雄卡牌等）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLS_CAST_TWICE | 283 | 同一 OnTagChanged 分支中并列，共享后续处理逻辑 |

## 值语义

值类型无法从客户端确定（代码仅展示了相等比较 `tag != GAME_TAG.DECK_POWER_UP`，未展示值读取或赋值语义）。从名称推断（"DECK" + "POWER UP"），**推测**此 tag 与卡组强化效果相关，但具体机制和值类型无法从客户端代码验证。
