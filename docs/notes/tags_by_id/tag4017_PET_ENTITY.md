# PET_ENTITY (4017)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：PET_ENTITY 是宠物实体标记——属于酒馆战棋宠物系统（Pet System）。该 tag 用于将特定 Entity 标记为"宠物类型"实体，以区分于普通随从或英雄实体。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用，dbf 中也无任何记录（CARD_TAG 为 0，无 KEYWORD_TEXT 等）。此 tag 的赋值和消费逻辑完全在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：389）
```csharp
PET_ENTITY = 4017,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_ID | 4079 | 宠物 ID——推测与 PET_ENTITY 配合使用，标识具体宠物类型 |
| PET_VARIANT_ID | 4037 | 宠物变体 ID——推测标识宠物的外观/皮肤变体 |
| PET_SMALL_XP_TRIGGER_COUNT | 4076 | 宠物小经验触发计数——推测与宠物升级系统相关 |
| PET_TREATS_FED | 4280 | 宠物已喂食次数——推测跟踪宠物喂养进度 |
| PET_LEVELOVERRIDE | 4452 | 宠物等级覆写——推测用于强制设定宠物等级 |
