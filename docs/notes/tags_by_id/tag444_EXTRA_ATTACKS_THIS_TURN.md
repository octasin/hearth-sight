# EXTRA_ATTACKS_THIS_TURN (444)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 追踪一个角色在**本回合**获得的额外攻击次数（Extra Attacks This Turn）。在炉石中，随从/英雄通常每回合只能攻击一次——此 tag 推测用于记录超出正常次数的额外攻击机会（如风怒提供 1 次、多重攻击效果提供 N 次）。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1283）

```csharp
// Token: 0x04010BF7 RID: 68599
EXTRA_ATTACKS_THIS_TURN = 444,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| AUTO_ATTACK | 457 | 枚举中相邻（行 1281），同属攻击机制 tag 群组，从命名模式推断关联 |
| WINDFURY | 189 | 从名称推断——风怒提供额外攻击次数，可能与此 tag 协作 |
