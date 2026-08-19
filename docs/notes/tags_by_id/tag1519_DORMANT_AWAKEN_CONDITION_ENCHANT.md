# DORMANT_AWAKEN_CONDITION_ENCHANT (1519)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 41 条记录 (CARD_TAG 41)

## 机制

dbf 中有 41 张卡牌配置了 DORMANT_AWAKEN_CONDITION_ENCHANT，值均为 1。从名称推断，此 tag 与"休眠"（Dormant）机制的唤醒条件有关。"DORMANT_AWAKEN_CONDITION" 暗示这是一个附魔（Enchant）ID 引用——休眠随从在满足条件后唤醒，此 tag 存储触发唤醒的附魔（enchantment）ID。

推测工作方式：卡牌在 dbf 中预设此 tag，值为某附魔的 ID；当该附魔效果被触发（如"在你的回合开始时唤醒"），休眠随从解除休眠状态。客户端无代码引用，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1389）
```csharp
DORMANT_AWAKEN_CONDITION_ENCHANT,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 41 | 41 张卡牌，值均为 1——推测为布尔标记或附魔 ID=1 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DORMANT | 1099 | 同机制——休眠状态本体（推测） |
| DORMANT_AWAKEN_CONDITION | 不详 | 同域——唤醒条件标记（推测） |
