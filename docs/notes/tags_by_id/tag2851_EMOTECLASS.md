# EMOTECLASS (2851)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 770 条记录 (CARD_TAG 770) | `_query_card_tag.py` → 770 cards

## 机制

从名称推断：此 tag 将卡牌/英雄按职业维度映射到对应的表情集合（emoji 或语音表情），客户端据此显示职业对应的表情动画。

dbf 中 770 条记录，值为枚举型，范围 1-11（恰好 11 个不同值，每个值对应一个职业）。与 `EMOTECHARACTER`（2839）不同——后者按"角色"维度映射（755 条记录，180+ 不同值），而 EMOTECLASS 按"职业"维度映射（770 条记录，仅 11 个值）。所有记录 `isReferenceTag=0`、`isPowerKeywordTag=0`。

推测 EMOTECLASS 在需要以职业身份显示表情时触发（如对战开始时按职业播放表情），而 EMOTECHARACTER 在需要以具体角色/皮肤身份显示表情时触发。此角色/职业的划分方式和触发时机仅基于命名推断，未在客户端代码中验证。

客户端代码不可得，写入由服务端控制。tag 值为 dbf 静态配置，对局中不变化。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：559）
```csharp
// Token: 0x04010A8D RID: 68237
EMOTECLASS = 2851,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 770 | 770 张卡牌，值范围 1-11（11 个不同值，推测对应 11 个职业）。`isReferenceTag=0`，`isPowerKeywordTag=0` |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EMOTECHARACTER | 2839 | 同为表情系统 tag，按角色维度映射表情（推测）。命名模式一致（EMOTE*），ID 相邻（2839/2851） |

## 值语义

**类型**：枚举

| 值 | 含义 |
|----|------|
| 1-11 | 表情职业编号（每个值对应一个职业的表情集合，推测按职业 ID 顺序排列） |
| 0 或缺失 | 无职业表情 |
