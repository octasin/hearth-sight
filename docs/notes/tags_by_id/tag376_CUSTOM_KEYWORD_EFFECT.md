# CUSTOM_KEYWORD_EFFECT (376)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，CUSTOM_KEYWORD_EFFECT 可能用于标记或触发"自定义关键字效果"——即某些卡牌具有非标准关键字，但其效果需要特殊的关键字视觉表现。推测它可能作为某种映射机制，将自定义效果与关键字提示联系起来。

客户端代码中未找到此 tag 的消费逻辑，CARD_TAG.json 中无记录，dbf 中也无记录。无法确认此 tag 是否在实际游戏中被使用——可能是仅服务端使用的 tag，也可能是废弃的残留枚举值。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1169）
```csharp
CUSTOM_KEYWORD_EFFECT,
```
枚举值隐式递增（前序有 `MULTIPLY_BUFF_VALUE` 等隐式赋值），根据 `_query_tag_index.py` 验证为 `CUSTOM_KEYWORD_EFFECT = 376`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| AI_MUST_PLAY | 367 | 推测：在 GAME_TAG.cs 中位置相近（CUSTOM_KEYWORD_EFFECT 行 1169，AI_MUST_PLAY 行 1149），但从语义看两者差异较大——AI_MUST_PLAY 是具体机制（自动施放），CUSTOM_KEYWORD_EFFECT 是泛型机制（自定义关键字）。关联仅基于枚举位置 |

注意：该关联完全是推测，无代码或数据证据支撑。
