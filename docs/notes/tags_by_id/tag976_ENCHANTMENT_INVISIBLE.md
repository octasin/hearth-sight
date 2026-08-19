# ENCHANTMENT_INVISIBLE (976)

## 机制

将附魔（enchantment）标记为不可见——带有此 tag 的附魔不会出现在实体的附魔显示列表中。

`Entity.GetDisplayedEnchantments()` 在构建显示用的附魔列表时，会过滤掉所有带此 tag 的附魔（`list.RemoveAll(enchant => enchant.HasTag(ENCHANTMENT_INVISIBLE))`）。这意味着某些卡牌的附魔效果虽然存在且正常生效，但在 UI 上不显示——附魔功能不受影响，仅 UI 可见性被控制。

CARD_TAG 中 411 条记录，全部值为 1（布尔型），2 条同时标记为 isPowerKeywordTag。大量卡牌使用此 tag 隐藏附魔显示，表明这是一个常见的 UI 控制机制。

### 值的来源

来自 dbf 卡牌数据（静态定义）。

### 生命周期

随附魔实体创建时加载。对局期间不会变化。在 UI 渲染时（GetDisplayedEnchantments）消费。

## 代码引用

### Entity.cs — `GetDisplayedEnchantments()`（行：2507-2514）

```csharp
public List<global::Entity> GetDisplayedEnchantments(bool unique = false)
{
    List<global::Entity> list = new List<global::Entity>(this.GetAttachments());
    list.RemoveAll((global::Entity enchant) => enchant.HasTag(GAME_TAG.ENCHANTMENT_INVISIBLE));
    if (!unique) { return list; }
    // ... uniquify logic ...
}
```

构建显示用附魔列表时过滤掉所有带此 tag 的附魔实体。

## 关联 tag

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端仅在 Entity.cs 的 `GetDisplayedEnchantments` 中找到此 tag 的使用。未找到其他 tag 的直接代码关联。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 附魔正常显示（默认） |
| 1 | 附魔在 UI 附魔列表中隐藏 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 411 条记录中常见的使用场景——哪些类型的关键字/aura 使用此 tag 隐藏附魔图标 | 具体卡牌名称未从 dbf CARD 表反查 | 数量大（411条）表明这是常见模式 |
