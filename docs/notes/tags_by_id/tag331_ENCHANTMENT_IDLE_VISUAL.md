# ENCHANTMENT_IDLE_VISUAL (331)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site | 🔵 客户端可验证
> `_query_dbf_tag.py` → 2893 条记录 (CARD_TAG) | `_query_card_tag.py` → 2893 cards

## 机制

ENCHANTMENT_IDLE_VISUAL 控制附魔（enchantment）在"待机"（idle）状态下的视觉特效类型。它是 `TAG_ENCHANTMENT_VISUAL` 枚举 tag，与相邻的 `ENCHANTMENT_BIRTH_VISUAL` (330) 组成同一视觉系统的两个阶段——诞生（birth）和待机（idle）。

客户端通过 EntityDef 上的专用方法 `GetEnchantmentIdleVisual()` 读取此 tag，返回类型化的 `TAG_ENCHANTMENT_VISUAL` 枚举值。Tags.cs 的展示逻辑中，ID 330-331 被归入同一分支处理——值被强制转换为 `TAG_ENCHANTMENT_VISUAL` 并调用 `.ToString()` 获取枚举名（详见 tag 330 的文档中 Tags.cs 代码块）。此方法的具体调用时机未在 index 记录的 1 个代码文件中暴露。

CARD_TAG 中有 2893 条记录，值分布为 0 (2085 条)、1 (660 条)、2 (117 条)、3 (31 条)，均为非引用 tag（isReferenceTag: 0, isPowerKeywordTag: 0）。值分布与 ENCHANTMENT_BIRTH_VISUAL (330) 高度相似（同样 0 占 ~72%、1 占 ~23%、2 占 ~4%、3 占 ~1%），表明大多数附魔的诞生和待机视觉使用相同的枚举值配置。

### 值的来源

dbf 静态配置。CARD_TAG 中的值直接决定附魔待机时的视觉特效类型。客户端代码中未见 SetTag 写入——推测值在卡牌数据中预设。

### 生命周期

推测对局开始时从 CARD_TAG 加载。附魔处于待机状态时相关系统读取此值。对局过程中值推测不变（无 SetTag 调用点）。

## 代码引用

### EntityDef.cs — `GetEnchantmentIdleVisual()`（行：67-70）

```csharp
public TAG_ENCHANTMENT_VISUAL GetEnchantmentIdleVisual()
{
    return base.GetTag<TAG_ENCHANTMENT_VISUAL>(GAME_TAG.ENCHANTMENT_IDLE_VISUAL);
}
```

EntityDef 提供类型化的 Getter 方法，与 `GetEnchantmentBirthVisual()`（行 61-64）使用相同的 `TAG_ENCHANTMENT_VISUAL` 枚举类型。两者是同一视觉系统的一对方法。

注：Tags.cs 也将 ENCHANTMENT_IDLE_VISUAL (331) 与 ENCHANTMENT_BIRTH_VISUAL (330) 归入同一分支处理（`game_TAG - ENCHANTMENT_BIRTH_VISUAL > 1` 的范围判断），详见 tag 330 的 Tags.cs 代码引用块。index 未将其计为 331 的独立引用（因为代码中以 330 为基准做范围判断），但功能上覆盖了 331。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENCHANTMENT_BIRTH_VISUAL | 330 | 相邻枚举值，同一视觉系统的诞生阶段。共享 EntityDef 类型化 Getter 模式、Tags.cs 展示分支、TAG_ENCHANTMENT_VISUAL 枚举类型 |

## 值语义

**类型**：枚举 (`TAG_ENCHANTMENT_VISUAL`)

| 值 | CARD_TAG 记录数 | 推测含义 |
|----|----------------|---------|
| 0 | 2085 | 默认/无特殊待机特效（大多数附魔使用） |
| 1 | 660 | 第二类视觉特效 |
| 2 | 117 | 第三类视觉特效 |
| 3 | 31 | 第四类视觉特效（最少见） |

`TAG_ENCHANTMENT_VISUAL` 枚举的具体定义未在 Assembly-CSharp/ 中找到——推测定义在 Unity 资源或未反编译的 DLL 中。值分布与 ENCHANTMENT_BIRTH_VISUAL 高度一致，推测两者使用相同的枚举值对应相同的视觉风格。
