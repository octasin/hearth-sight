# DURABILITY_DEPRECATED (187)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 3 records (CARD_TAG.json)
> `_query_card_tag.py` → 3 cards

## 机制

武器耐久度的旧版 tag。enum 名称中的 `_DEPRECATED` 后缀表明此 tag 已被弃用 -- 后续版本中耐久度改用其他方式存储。当前客户端 C# 代码中无 HasTag/GetTag/SetTag 调用。

dbf 中仍有 3 张武器卡牌通过此 tag 静态设置了耐久值（cardId: 118115/118145/118152），值分别为 2 或 3，对应卡牌的基础耐久度。这些记录的 `isReferenceTag` 为 0，是直接数值赋值而非引用其他实体。

从名称推断：此 tag 原是武器属性的存储方式。被弃用后，运行时耐久度的增减由服务端规则层通过替代机制处理。客户端代码不可得，写入方由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：411）

```csharp
ATK = 47,
DURABILITY_DEPRECATED = 187,
ARMOR = 292,
```

enum 名称中的 `_DEPRECATED` 后缀直接表明弃用状态。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 3 | cardId: 118115 (value=2), 118145 (value=3), 118152 (value=3)；均为武器卡牌，value 对应初始耐久值 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ATK | 47 | 武器两大属性（攻击力 + 耐久），enum 定义中与 DURABILITY_DEPRECATED 相邻 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 1+ | 武器剩余耐久度（dbf 静态预设值） |
| 0 | 耐久耗尽，武器将被摧毁 |
