# COLOSSAL_LIMB (2248)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 61 条记录 (CARD_TAG.json) | `_query_card_tag.py` -> 61 cards

## 机制

dbf 数据：61 张卡牌的 CARD_TAG 中 COLOSSAL_LIMB = 1，无 isReferenceTag 或 isPowerKeywordTag 记录。所有记录的值均为 1，推测此 tag 为布尔标记。

从名称推断：此 tag 标记巨型随从（Colossal）的肢体部件（Limb）。Colossal 是"探寻沉没之城"扩展包的随从关键字——巨型随从在召唤时会附带肢体，肢体与主体协同作战。此 tag 用于区分随从是肢体部件而非主体。客户端代码不可得，写入由服务端控制。

枚举上下文：COLOSSAL_LIMB (2248)、COLOSSAL (2247)、COLOSSAL_LIMB_ON_LEFT (2469) 三者构成 Colossal 系统标签组——分别标记主体、肢体、左侧肢体。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1651）
```csharp
COLOSSAL_LIMB,
```
注意：枚举值隐式自增为 2248（前一项 COLOSSAL = 2247）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 61 | 全部值为 1；0 isReferenceTag；0 isPowerKeywordTag |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COLOSSAL | 2247 | 同类——标记巨型随从主体，枚举中紧随 |
| COLOSSAL_LIMB_ON_LEFT | 2469 | 同类——标记巨型随从左侧肢体，同为肢体子系统 |
