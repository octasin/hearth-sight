# BACON_IS_BOB_QUEST (2732)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

BACON_IS_BOB_QUEST 标记一个实体是否为酒馆战棋中"鲍勃的任务"（Bob's Quest）实体。客户端唯一消费点在 `EntityBase.IsBobQuest()` 方法中——通过 `HasTag` 检查实体是否有此 tag，返回布尔值。

`IsBobQuest()` 是 EntityBase 上多个实体类型判断方法之一（与 `IsSecret()`、`IsQuest()` 等并列），被其他客户端代码调用以区分实体类型并作出相应的 UI 或逻辑决策。具体的调用方在 index 中未单独记录（此 tag 仅 Index 到一个 HasTag 调用）。

dbf 仅 2 条 CARD_TAG 记录（值均为 1），推测此 tag 在 dbf 中仅为静态标记——实际判断以运行时的 tag 值为准。写入方推测在服务端。

## 代码引用

### EntityBase.cs — IsBobQuest（行: 598-601）

```csharp
		public bool IsBobQuest()
		{
			return this.HasTag(GAME_TAG.BACON_IS_BOB_QUEST);
		}
```

唯一的客户端消费代码——简单的 `HasTag` 检查，返回布尔值。与同一文件中的 `IsSecret()`（SECRET=219）和 `IsQuest()`（QUEST）并列。

### GAME_TAG.cs — 枚举定义（行: 1773）

```csharp
		BACON_IS_BOB_QUEST = 2732,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | 全部值为 1（布尔语义），isReferenceTag: 0 |

仅 2 条 CARD_TAG 记录，值均为 1。全量来自 CARD_TAG。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SECRET | 219 | EntityBase 中并列的类型判断方法——`IsSecret()` 与 `IsBobQuest()` 同为实体类型判断系列 |

## 值语义

**类型**：布尔（从 `HasTag` 存在性判断推断）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 不是鲍勃的任务 |
| 1 或存在此 tag | 实体是鲍勃的任务 |

写入方推测在服务端，dbf 中仅 2 条静态标记。
