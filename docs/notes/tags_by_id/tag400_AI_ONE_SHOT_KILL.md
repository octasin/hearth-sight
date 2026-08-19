# AI_ONE_SHOT_KILL (400)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
>
> **三无 tag**：无客户端消费代码 + 无 dbf 记录。

## 机制

从名称推断，此 tag 可能为 AI 控制的"一击必杀"模式标记，可能用于单人冒险模式的敌方 AI 行为控制或调试/测试模式。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端或 AI 系统控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1209）
```csharp
AI_ONE_SHOT_KILL,
```

## 关联 tag

无明确关联 tag。
