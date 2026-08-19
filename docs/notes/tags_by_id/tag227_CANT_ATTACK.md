# CANT_ATTACK (227)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 15 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 15 cards

## 机制

从名称和 dbf 数据推断：此 tag 标记随从"不能攻击"。15 张卡牌在 CARD_TAG 中静态携带此 tag，值均为 1，其中 1 条为 isReferenceTag（引用 tag）。所有携带此 tag 的卡牌天生无法发起攻击。此外，冻结（FROZEN）等运行时效果也可能动态设置此 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：889）
```csharp
CANT_ATTACK = 227,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 15 | 全部值为 1，布尔型标记；1 条 isReferenceTag=1 |

**值分布**：`{1: 15}` — 仅布尔型标记，值为 1 表示"不能攻击"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_BE_ATTACKED | 245 | 互补限制——阻止被攻击方的方向 |
| EXHAUSTED | 43 | 随从攻击后进入 exhausted 状态，通常伴随无法再次攻击 |
| CANNOT_ATTACK_HEROES | 413 | 更细粒度的攻击限制——只能攻击随从，不能攻击英雄 |
