# BOSS (556)

> **数据状态**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 9 条记录（8 CARD_TAG + 1 KEYWORD_TEXT） | `_query_card_tag.py` → 8 条记录

## 机制

此 tag 标记一个实体为"首领"（Boss）——通常用于冒险模式/单人模式中的首领敌人。

从 KEYWORD_TEXT 数据看，`GLOBAL_KEYWORD_BOSS` 是此 tag 的关键词文本键，用于在提示面板中显示"首领"文本。从 CARD_TAG 数据看（8 条记录，7 条为 isReferenceTag=1），此 tag 的 8 张卡牌中有 7 张被其他卡牌引用——这符合首领卡牌的特征（通常是一组冒险关卡的独特首领）。

推测此 tag 在游戏中的作用：标记该实体具有首领身份（不可被某些效果影响，如精神控制类效果通常对首领无效），同时在 UI 上显示首领关键词提示。

此 tag 在客户端 C# 代码中无 HasTag/GetTag/SetTag 调用，仅在 KEYWORD_TEXT 中有文本定义。值的写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1323）
```csharp
BOSS = 556,
```

## 关联 tag

无明确关联 tag。可能与不可被控制类 tag（如 CANT_BE_TARGETED_BY_HERO_POWERS 等免疫机制）有关联。

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 1 | 该实体为首领 |
| 0 | 非首领 |
