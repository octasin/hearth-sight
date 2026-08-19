# DORMANT_VISUAL (1090)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 100 条记录 (CARD_TAG) | `_query_card_tag.py` → 100 cards

## 机制

从名称和 dbf 数据推断：DORMANT_VISUAL（休眠视觉）标记卡牌的休眠状态视觉效果。100 张卡牌的 CARD_TAG 中，绝大多数值为 1（布尔型标记），少量值为引用 tag（如 68065，指向另一张卡牌的 dbId）。推测此 tag 为纯视觉标记——当随从处于"休眠"状态时，客户端根据此 tag 显示特殊视觉效果（如休眠动画、灰暗色调等）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1385）
```csharp
DORMANT_VISUAL = 1090,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 100 | 99 条值为 1（布尔型标记），1 条值为 68065（引用 tag）；isReferenceTag 全为 0 |

**值分布**：`{1: 99, 68065: 1}` — 主要为布尔型标记，一条引用 tag 指向特定卡牌 dbId。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DORMANT | - | 推测为休眠的核心机制 tag，DORMANT_VISUAL 是视觉层面的补充（推测） |

无其他明确关联 tag（未在 index 中找到 DORMANT tag 的精确 ID）。
