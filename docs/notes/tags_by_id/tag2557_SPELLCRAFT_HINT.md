# SPELLCRAFT_HINT (2557)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG 2) | `_query_card_tag.py` → 2 cards

## 机制

从名称推断：此 tag 是 Spellcraft（法术工匠）关键词的 UI 提示标记。Spellcraft 是酒馆战棋中的关键字——拥有此关键字的角色每回合获得一张临时法术。

枚举名含 "HINT" 后缀，推测用于向客户端传递 Spellcraft 相关的状态信息，协助 UI 层做出正确的视觉呈现（如高亮可用状态、显示剩余次数）。dbf 中 2 张卡牌持有此 tag（cardId 97754 值为 1、cardId 117953 值为 2），两个不同值可能区分不同的 Spellcraft 状态（如"有可用"vs"已使用"）。

具体哪个 UI 组件消费此 tag、值在运行时由服务端推送还是客户端计算，客户端代码不可得。写入方未在客户端代码中。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1955）
```csharp
// Token: 0x04010C9A RID: 68762
SPELLCRAFT_HINT = 2557,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | cardId 97754（值 1, `isReferenceTag=1`）、cardId 117953（值 2, `isReferenceTag=0`） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SPELLCRAFT_ID | 2359 | 同属 Spellcraft 机制——酒馆战棋中标识 Spellcraft 具体内容（推测为引用某 Spellcraft 定义的 ID） |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 1 | 推测：Spellcraft 可用或有某种状态（cardId 97754） |
| 2 | 推测：另一种 Spellcraft 状态（cardId 117953） |
