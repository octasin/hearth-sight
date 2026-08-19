# BACON_FODDER (3668)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 11 条记录 (CARD_TAG.json 10 + KEYWORD_TEXT.json 1)
> `_query_card_tag.py` → 10 cards

## 机制

BACON_FODDER 是酒馆战棋中"饲料"机制的标记 tag。从名称和游戏字符串推断：拥有此 tag 的随从在酒馆中时，会将自身随机喂给一个友方恶魔（"While in the Tavern, this feeds itself to a random friendly Demon." / "在酒馆中时，会将自身随机喂给一个友方恶魔。"）。

CARD_TAG 中 10 条记录，全部值为 1、全部带有 isReferenceTag=1。tag 值通过 dbf 引用系统间接关联到卡牌。客户端 4093 个 .cs 文件中无针对 tag 3668 的 HasTag/GetTag/SetTag 调用——写入和消费逻辑均在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2245）
```csharp
BACON_FODDER = 3668,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 10 | 所有值=1, 全部 isReferenceTag=1——通过 tag 引用间接关联 |
| KEYWORD_TEXT | 1 | m_ID=415, 关键词文本键名 `GLOBAL_KEYWORD_BACON_FODDER`, 英文 "Fodder"，中文 "饲料" |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_FODDER_TOOLTIP | 4664 | 饲料 tooltip 显示控制——TooltipPanelManager.cs 中有消费代码检查此 tag |
| BACON_FODDERS_IN_REFRESH | 4664 | 同 ID 4664 的另一枚举别名——与 BACON_FODDER_TOOLTIP 共享同一 tag 值，表示刷新中饲料数量 |

注：`BACON_FODDER_COUNT` 是游戏字符串键名（GLOBAL.txt 中定义 "Fodders in Refresh"），不是 GAME_TAG 枚举成员——不要与上述 tag 混淆。

## 值语义

**类型**：布尔（基于现有数据推断）

| 值 | 含义 |
|----|------|
| 1 | 所有 10 条记录均为 1——标记为饲料随从 |
