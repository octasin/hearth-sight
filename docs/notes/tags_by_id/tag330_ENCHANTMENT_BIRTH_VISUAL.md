# ENCHANTMENT_BIRTH_VISUAL (330)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 2921 条记录 (CARD_TAG) | `_query_card_tag.py` → 2921 cards

## 机制

ENCHANTMENT_BIRTH_VISUAL 控制附魔（enchantment）在"诞生"（被应用到实体上）时的视觉特效类型。它是一个枚举 tag，值为 `TAG_ENCHANTMENT_VISUAL` 枚举，决定附魔出现时播放哪种视觉特效。

客户端通过 EntityDef 上的专用方法 `GetEnchantmentBirthVisual()` 读取此 tag，返回类型化的 `TAG_ENCHANTMENT_VISUAL` 枚举值。此方法的具体调用时机（是附魔创建时、进入战场时、还是视觉效果管理器轮询时）未在 index 记录的 2 个代码文件中暴露。

Tags.cs 的 tag 值展示逻辑中，此 tag 的值被强制转换为 `TAG_ENCHANTMENT_VISUAL` 并调用 `.ToString()` 获取可读的枚举名——与 `ENCHANTMENT_IDLE_VISUAL` (331) 共享同一处理分支。两者 ID 连续（330-331），是同一视觉系统的两个阶段。

CARD_TAG 中有 2921 条记录，值分布为 0 (2047 条)、1 (727 条)、2 (113 条)、3 (34 条)，均为非引用 tag（isReferenceTag: 0, isPowerKeywordTag: 0）。此 tag 通过 dbf 静态配置，不同卡牌的附魔有不同的视觉风格。

### 值的来源

dbf 静态配置。CARD_TAG 中的值直接决定附魔诞生时的视觉特效类型。客户端代码中未见 SetTag 写入——推测值在卡牌数据中预设，运行时由服务端或游戏引擎根据 CARD_TAG 配置应用。

### 生命周期

推测对局开始时从 CARD_TAG 加载。每当附魔被应用时，相关系统读取此值以确定诞生特效。对局过程中值推测不变（无 SetTag 调用点）。

## 代码引用

### EntityDef.cs — `GetEnchantmentBirthVisual()`（行：61-64）

```csharp
public TAG_ENCHANTMENT_VISUAL GetEnchantmentBirthVisual()
{
    return base.GetTag<TAG_ENCHANTMENT_VISUAL>(GAME_TAG.ENCHANTMENT_BIRTH_VISUAL);
}
```

EntityDef 提供类型化的 Getter 方法，以 `TAG_ENCHANTMENT_VISUAL` 枚举类型读取此 tag。相邻的 `GetEnchantmentIdleVisual()` 方法（行 67-70）使用相同模式读取 `ENCHANTMENT_IDLE_VISUAL` (331)，两者共享同一枚举类型。

### Tags.cs — Tag 值展示分支（行：78-82, 182-185）

```csharp
// 范围判断：330-331 归入同一分支
if (game_TAG - GAME_TAG.ENCHANTMENT_BIRTH_VISUAL > 1)
{
    goto IL_1DA;
}
goto IL_1AC;

// IL_1AC: 将值转为 TAG_ENCHANTMENT_VISUAL 枚举并获取其字符串表示
IL_1AC:
try
{
    TAG_ENCHANTMENT_VISUAL tag_ENCHANTMENT_VISUAL = (TAG_ENCHANTMENT_VISUAL)val;
    arg2 = tag_ENCHANTMENT_VISUAL.ToString();
    goto IL_1DA;
}
catch (Exception)
{
    goto IL_1DA;
}
```

Tags.cs 的 tag 值展示逻辑中，ID 在 330-331 范围内的 tag 被强制转换为 `TAG_ENCHANTMENT_VISUAL` 枚举并调用 `.ToString()` 获取可读名称。这确认了 ENCHANTMENT_BIRTH_VISUAL 和 ENCHANTMENT_IDLE_VISUAL 共享同一枚举类型，两者在展示层被统一处理。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENCHANTMENT_IDLE_VISUAL | 331 | 相邻枚举值，同一视觉系统的待机阶段。EntityDef.cs 中也有对应的 `GetEnchantmentIdleVisual()` 方法；Tags.cs 中归入同一分支（同枚举类型，ID 连续） |

## 值语义

**类型**：枚举 (`TAG_ENCHANTMENT_VISUAL`)

| 值 | CARD_TAG 记录数 | 推测含义 |
|----|----------------|---------|
| 0 | 2047 | 默认/无特殊诞生特效（大多数附魔使用） |
| 1 | 727 | 第二类视觉特效 |
| 2 | 113 | 第三类视觉特效 |
| 3 | 34 | 第四类视觉特效（最少见） |

`TAG_ENCHANTMENT_VISUAL` 枚举的具体定义（各值对应的枚举名称如 NONE/SIMPLE/RARE 等）未在 Assembly-CSharp/ 中找到——推测定义在 Unity 资源或未反编译的 DLL 中。视觉特效的具体表现（动画、粒子效果等）由游戏引擎根据枚举值查找对应资源。
