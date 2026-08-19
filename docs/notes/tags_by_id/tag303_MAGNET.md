# MAGNET (303)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，MAGNET 可能与"磁力"机制有关。注意：GAME_TAG.cs 中还存在 `MAGNETIC = 849`（磁力关键字），MAGNET (303) 与 MAGNETIC (849) 是两个不同的 tag，枚举值相差很大（303 vs 849），推测它们可能在不同版本或不同系统中引入。从名称推断，MAGNET 可能是磁力效果中的一个内部状态标记，而非卡牌表面的关键字。

客户端代码中未找到此 tag 的消费逻辑，CARD_TAG.json 中无记录，dbf 中也无记录。无法确认此 tag 是否在实际游戏中被使用——可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。

GAME_TAG.cs 中相邻枚举值为 `NEXT_ALLY_BUFF = 302` 和 `FIRST_CARD_PLAYED_THIS_TURN = 304`，与 MAGNET 无明显语义关联。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：985）
```csharp
MAGNET,
```
枚举值隐式递增自 `NEXT_ALLY_BUFF = 302`，因此 `MAGNET = 303`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAGNETIC | 849 | 推测：名称相似，可能属于磁力机制的不同状态标记。注意两个 tag 枚举值相差很大（303 vs 849），暗示可能来自不同系统/版本 |

注意：该关联完全是推测，无代码或数据证据支撑。
