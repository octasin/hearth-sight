# IS_ADVENTURE_SCENARIO (1172)

> **三无 tag** — Tier 2 | `_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

从名称推断："IS_ADVENTURE_SCENARIO" 推测是一个布尔标记，用于标识当前对局是否为冒险模式场景。可能用于客户端判断是否显示冒险专属 UI（如首领技能预览、特殊规则提示等）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1575）
```csharp
IS_ADVENTURE_SCENARIO = 1172,
```

## 关联 tag

无明确关联 tag。
