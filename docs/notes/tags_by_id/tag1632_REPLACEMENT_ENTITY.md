# REPLACEMENT_ENTITY (1632)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录
> **三无 tag** — 无客户端消费代码 + 无 dbf 记录

## 机制

从名称推断：此 tag 标记一个实体为"替换实体"。推测用于标识由卡牌效果生成的替代性实体（如变形、复制、召唤替代物等机制中的目标实体）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1361）
```csharp
REPLACEMENT_ENTITY = 1632,
```

## 关联 tag

无明确关联 tag。
