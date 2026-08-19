# SECRET_LOCKED (2676)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> **三无 tag** — 无客户端消费代码、无 dbf 记录、无字符串

## 机制

从名称推断：此 tag 可能与奥秘（Secret）的"锁定"状态有关——推测用于标记一个奥秘是否被锁定（无法触发）。客户端代码中未发现任何 HasTag/GetTag/SetTag 引用，dbf 中无记录。所有行为由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1967）
```csharp
SECRET_LOCKED = 2676,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SECRET | 219 | 功能相关——SECRET 标记实体为奥秘，SECRET_LOCKED 推测用于控制奥秘是否可触发 |

## dbf 数据

无 dbf 记录。
