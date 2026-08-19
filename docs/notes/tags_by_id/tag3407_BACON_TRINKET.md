# BACON_TRINKET (3407)

## 机制

BACON_TRINKET 是酒馆战棋饰品（Trinket）的 per-entity marker tag。游戏字符串将饰品定义为 "A powerful bonus that can be bought on a specific turn."（可以在特定回合购买的强大加成）。

CARD_TAG 中有 333 条记录（值为 0 或 1），其中 11 条 isReferenceTag=1，其余 322 条 isReferenceTag=0。这表明该 tag 主要用于直接在 dbf 中标记卡牌实体是否为饰品，少数记录通过引用系统间接关联。isReferenceTag=1 的含义是：此 tag 的值并非直接在卡牌上定义，而是由 dbf 引用系统中的另一条记录决定（引用方向在客户端代码中不可跟踪）。

注意：不要与 BACON_TRINKETS_ACTIVE（tag 3740）混淆。BACON_TRINKETS_ACTIVE 是全局开关——控制饰品系统是否整体激活，在 GameState.cs 和 MulliganManager.cs 中有消费代码。BACON_TRINKET（3407）是 per-entity marker——标记单个实体是否为饰品。两者的分工类似于"系统开关"vs"个体标记"。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端仅找到 GAME_TAG.cs 中的枚举定义（第 2179 行），未找到任何针对 tag 3407 的 HasTag / GetTag / SetTag 调用。

### 值的来源

CARD_TAG 中大部分记录（322 条）isReferenceTag=0，值直接来自 dbf 数据。少数（11 条）isReferenceTag=1，通过引用系统间接关联。游戏字符串提供了权威定义（GLOBAL.txt 第 287-288 行）。

### 生命周期

服务端 tag。客户端不读取也不写入此 tag。是否在对局中被设置或修改属于服务端逻辑。

## 代码引用

### GAME_TAG.cs — 枚举定义（行 2179）
```csharp
BACON_TRINKET = 3407,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到针对 tag 3407（BACON_TRINKET）的 HasTag / GetTag / SetTag 调用。

### 游戏字符串 — GLOBAL.txt（行 287-288）
```
GLOBAL_KEYWORD_BACON_TRINKET	Trinket
GLOBAL_KEYWORD_BACON_TRINKET_TEXT	A powerful bonus that can be bought on a specific turn.
```

### 易混淆：BACON_TRINKETS_ACTIVE (tag 3740)

以下代码引用的是 tag 3740（BACON_TRINKETS_ACTIVE），而非 tag 3407：

**GameState.cs — 行 174**:
```csharp
bool flag = this.m_gameEntity == null || this.m_gameEntity.GetTag(GAME_TAG.BACON_TRINKETS_ACTIVE) != 0;
```

**MulliganManager.cs — 行 3983**:
```csharp
return GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_TRINKETS_ACTIVE);
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRINKETS_ACTIVE | 3740 | 系统级开关——控制饰品系统是否整体激活；客户端有 HasTag/GetTag 消费代码 |
| BACON_TRINKET | 3407 | 自身——per-entity marker，标记单个实体是否为饰品 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非饰品 |
| 1 | 是饰品 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 在服务端的具体消费逻辑 | 服务端逻辑——客户端无 HasTag/GetTag/SetTag 调用 | 游戏字符串定义："A powerful bonus that can be bought on a specific turn" |
| 2 | 值与 BACON_TRINKETS_ACTIVE 的关系 | 两个 tag 的分工清晰（个体标记 vs 系统开关），但服务端是否联动未知 | 333 条记录的值分布（0/1）与 BACON_TRINKETS_ACTIVE 的关系在客户端不可观察 |
| 3 | isReferenceTag=1 的 11 条记录的引用方向和目标 | 客户端代码不可跟踪 dbf 引用链 | 引用系统的方向（谁引用谁）未知 |
