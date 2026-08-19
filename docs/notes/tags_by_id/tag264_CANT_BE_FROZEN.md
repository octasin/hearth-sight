# CANT_BE_FROZEN (264)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 4 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 4 cards

## 机制

从名称和 dbf 数据推断：此 tag 标记实体"不能被冻结"。携带此 tag 的实体免疫 FREEZE (208) 效果，不会被施加 FROZEN (260) 冻结状态。4 张卡牌在 CARD_TAG 中静态携带此 tag，值均为 1，全部为 isReferenceTag（引用 tag）——说明都是通过引用获得免疫冻结能力。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：933）
```csharp
CANT_BE_FROZEN,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 4 | 全部值为 1，布尔型标记；4 条 isReferenceTag=1（全部为引用 tag） |

**值分布**：`{1: 4}` — 仅布尔型标记，值为 1 表示"免疫冻结"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FROZEN | 260 | 互补——FROZEN 是冻结的"已被施加"状态，264 阻止冻结的施加 |
| FREEZE | 208 | 直接对抗——FREEZE tag 标记能造成冻结的实体，264 阻止此类效果 |
