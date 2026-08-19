# ENCHANTMENT_BANNER_TEXT (1135)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 92 records (CARD_TAG.json) | `_query_card_tag.py` → 92 cards

## 机制

ENCHANTMENT_BANNER_TEXT 为卡牌大图（BigCard）中的附魔横幅提供自定义文本。当一张卡牌拥有此 tag 时，EnchantmentBanner 系统会显示定制文本而非默认的附魔描述。

客户端中的消费逻辑分布在两个文件中：

1. **EnchantmentBanner.cs**：
   - 初始化时（行 54）：若实体没有 ENCHANTMENT_BANNER_TEXT、不是支线任务、不是目标实体，则跳过横幅渲染。
   - 运行时（行 183）：通过 `GetClientString(entity.GetTag(ENCHANTMENT_BANNER_TEXT))` 获取字符串资源——tag 值是一个客户端字符串 ID。
   - 更新文本（行 229）：`HasTag` 判断后调用 `GetCustomEnchantmentBannerText()` 获取定制文本。

2. **Entity.cs** `GetCustomEnchantmentBannerText()`：通过 `GameDbf.GetIndex().GetClientString(GetTag(ENCHANTMENT_BANNER_TEXT))` 将 tag 值转换为本地化字符串。

CARD_TAG 中有 92 条记录，tagValue 范围 1-9 和 72——这些值对应客户端字符串表中的不同文本条目（可能是不同的附魔进度描述如"还需要 X"等）。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 92 条记录，tagValue 为客户端字符串 ID——通过 `GameDbf.GetIndex().GetClientString()` 查表获得实际文本。

### 生命周期

卡牌的静态属性——对局初始化时由服务端设置，对局中不变。

## 代码引用

### EnchantmentBanner.cs — 横幅渲染前提（行：54）
```csharp
if (count == 0 && !entity.HasTag(GAME_TAG.ENCHANTMENT_BANNER_TEXT) 
    && !entity.IsSideQuest() && !entity.IsObjective())
{
    return;
}
```
无附魔面板、无自定义横幅文本、非支线任务、非目标时跳过横幅渲染。ENCHANTMENT_BANNER_TEXT 的存在是继续渲染的前提之一。

### EnchantmentBanner.cs — 获取客户端字符串（行：183）
```csharp
GameDbf.GetIndex().GetClientString(entity.GetTag(GAME_TAG.ENCHANTMENT_BANNER_TEXT));
```
通过 tag 值查询客户端字符串表获取本地化文本。此处在 `UpdateCustomBannerIcon` 前调用，为横幅准备文本数据。

### EnchantmentBanner.cs — `UpdateEnchantmentBannerText()` 文本选择（行：229-239）
```csharp
string text;
if (entity.HasTag(GAME_TAG.ENCHANTMENT_BANNER_TEXT))
{
    text = entity.GetCustomEnchantmentBannerText();
}
else if (entity.IsSideQuest())
{
    text = entity.GetCustomSideQuestBannerText();
}
else
{
    if (!entity.IsObjective())
```
HasTag 判断后调用 `GetCustomEnchantmentBannerText()` 获取文本。三种文本来源的优先级：自定义横幅 > 支线任务 > 目标/默认。

### Entity.cs — `GetCustomEnchantmentBannerText()`（行：1636-1638）
```csharp
public string GetCustomEnchantmentBannerText()
{
    return GameDbf.GetIndex().GetClientString(base.GetTag(GAME_TAG.ENCHANTMENT_BANNER_TEXT));
}
```
通过 tag 值查询客户端字符串表返回本地化文本。这是 tag 值的最终消费方式。

### GAME_TAG.cs — 枚举定义
```csharp
ENCHANTMENT_BANNER_TEXT = 1135,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST_PROGRESS | — | 同上下文：支线任务的附魔横幅使用 QUEST_PROGRESS/QUEST_PROGRESS_TOTAL 显示进度 |
| ENCHANTMENT_IDLE_VISUAL | — | 同实体的附魔系统：自定义横幅伴侣 tag |

## 值语义

**类型**：数值（客户端字符串 ID）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无自定义横幅文本——使用默认附魔描述或跳过横幅 |
| >0 | 客户端字符串 ID——通过 `GetClientString()` 查表获得本地化横幅文本 |
