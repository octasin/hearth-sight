# USES_CHARGES (4257)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 1 files, 1 call sites | depth: standard
> `_classify.py` → dbf: 1 records (CARD_TAG) | card_tag: 1 cards
> dbf_richness: normal

## 机制

此 tag 标记一个实体使用"充能"机制（类似法力水晶的多次使用次数限制）。当牌手试图使用一张随从攻击、但目标选择错误条件检查时，游戏会检查攻击来源是否带有此 tag——如果带有 `USES_CHARGES`，则触发充能相关的错误提示。

从名称推断，此 tag 用于区分使用充能次数的随从和普通随从。"Charge" 在此语境下指使用次数/充能（如 location 卡牌的多次使用），而非冲锋关键词。

### 值的来源

dbf 中 1 条 CARD_TAG 记录——静态配置到具体卡牌上。客户端不写入此 tag。

### 生命周期

卡牌加载时从 dbf 读取，对局期间不变。客户端在错误检查逻辑中读取。

## 代码引用

### PlayErrors.cs — `GetError()`（行 729）

```csharp
else
{
    if (errorSource.HasTag(GAME_TAG.USES_CHARGES))
    {
        return GameStrings.Get("GAMEPLAY_PlayErrors_REQ_SOURCE_MUST_HAVE_TAG_CHARGES");
    }
    goto IL_728;
}
```

在攻击合法性检查流程中，若攻击来源实体带有 `USES_CHARGES` tag，返回充能不足的错误提示字符串。该检查位于 TagScript 驱动的错误条件检查区域（附近有 `REQ_TARGET_HEALTH_LESS_THAN_EQUAL_MY_HEALTH` 等检查）。

## 关联 tag

无明确关联 tag。此 tag 为布尔标记，指示实体使用充能/使用次数机制，客户端仅通过 PlayErrors 中的 HasTag 检查来显示错误提示。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不使用充能机制 |
| 1 | 使用充能机制——攻击合法性检查时触发充能相关错误提示 |
