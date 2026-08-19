# BACON_ACTION_CARD (1437)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 14 条记录 (CARD_TAG 13 + SUBSET_RULE 1)

## 机制

dbf 中有 13 张卡牌配置了 BACON_ACTION_CARD，值均为 1；另有 1 条 SUBSET_RULE 引用。从名称推断，此 tag 标记酒馆战棋中的"行动卡牌"（Action Card）——推测指战棋中的铸币/法术类卡牌（如"刷新铸币"、"发现随从"等）或指在招募阶段可使用的非随从卡牌。与 IS_BACON_POOL_MINION (1456) 形成对照——后者标记随从池随从，本 tag 标记非随从的行动类卡牌（推测）。

写入由服务端控制，客户端无代码引用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：451）
```csharp
BACON_ACTION_CARD = 1437,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 13 | 13 张卡牌，值均为 1（推测为布尔标记） |
| SUBSET_RULE | 1 | 用于子集规则过滤 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IS_BACON_POOL_MINION | 1456 | 同域——战棋卡池随从标记，与 BACON_ACTION_CARD 区分卡牌类型（推测） |
