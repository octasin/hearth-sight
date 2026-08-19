# 卡图渲染：引擎内部静默失败模式

AlphaTool 批量渲染卡图时，某些卡会**静默失败**——无异常日志、无 NRE、`ImportJsonSelectAndRun` 汇报 `export=True changed=True`，但 `export/` 目录没有对应 PNG。

本文档记录已知失败模式及其在游戏引擎（`Assembly-CSharp.dll`）中的根因。适用于管道步骤 8 的缺失卡牌诊断。

**与 `card_type_export_support.md` 的关系**：后者按 cardType（tag 202）分类——哪些类型整体可渲染。本文档关注**可渲染类型内部**的 card-specific 失败。

---

## 失败分类总览

| 失败类别 | 根因位置 | 症状 | 受影响卡 |
|----------|----------|------|----------|
| cardDef null | `CreateActor` → `GetCardDef()` 返回 null | 无 CreateActor 日志，无输出 | 半成品卡（缺视觉 prefab） |
| mercenary role 路径 | `CreateActor` → `SetupUICardText` → `GetPowersText` 返回 null | CreateActor 成功，TakeObjectSnapshot 返回 null | MINION + tag_218≥1 |
| autoexport 时序 | `Start()` 立即触发导入，资产未加载 | NRE 或 snapshot null | HERO、BG_TRINKET、PET |
| cardText + `string.Format` 直调 | 特定 CardTextBuilder 不用 TryFormat | `FormatException`（若 `{某张牌}` text） | builder 4/5/14/15/30/37/38 |
| cardText 命名花括号 → Actor.FormatException | `Actor.ShowImpl` 对文本调 `string.Format`，遇 `{某张牌}` 非数字花括号崩 | `FormatException` → PNG 不产出 | builder 23 MINION 卡（cardText 覆盖时） |

---

## 1. cardDef null

### 现象

`GetEntityDef` 成功返回，`CreateActor` 中 `entityDef` 非 null 但 `GetCardDef()` 返回 null。

### 根因

`CardDef` 是卡牌的视觉 prefab 定义，存放在 asset bundle 中。离线模式下某些 asset bundle 不会被加载（Core set、Duels 模式专属 bundle），导致这些卡的 CardDef 缺失。

### 已知受影响的卡（2026-06-24 基线全量）

| cardID | dbf_id | cardType | 说明 |
|--------|--------|:---:|------|
| PVPDR_Hero_Kulzon | 63476 | HERO (3) | Duels 英雄 |
| CORE_CS2_073 | 69620 | SPELL (5) | Core set 法术 |
| CORE_EX1_316 | 111456 | SPELL (5) | Core set 法术 |
| CORE_VAN_EX1_563 | 111466 | MINION (4) | Core/Vanilla 随从 |

### 判定方法

`cardDef is null` 是**非时序问题**（5s/10s 延迟梯度复测结果相同）。这些卡的 entity 定义存在但视觉资源没跟上——开发做了一半没做完的卡。管道实现应将首轮全量导出后发现的 cardDef null 卡记入黑名单，后续增量导出直接跳过。

---

## 2. Mercenary role MINION 渲染路径

### 现象

MINION 类型（tag 202=4）、`tag_218 ≥ 1`（mercenary role）的卡，`CreateActor` 成功返回 gameObject，但 `RenderAndSaveImpl` 协程中 `TakeObjectSnapshot` 返回 null → `SavePNG` 被跳过 → 无 PNG 输出，无任何错误日志。

### 根因链

整条链涉及两个文件和三个方法：

#### 第一步：CreateActor 的特殊分支（AlphaTool.cs:689）

```csharp
if (entityDef.GetMercenaryRole() > TAG_ROLE.INVALID    // tag_218 ≥ 1
    && entityDef.GetCardType() == TAG_CARDTYPE.MINION
    && entityDef.GetCardTextInHand() != null
    && entityDef.GetCardTextInHand() != string.Empty)
{
    component.SetupUICardText(true, entityDef.GetCardTextInHand());
}
```

此分支设置 `m_showUICardText = true`，改变了 Actor 的文本渲染路径。

#### 第二步：GetPowersText 跳过正常路径（Actor.cs:3840）

```csharp
protected string GetPowersText(out bool isGameplayMercenary)
{
    string text = null;
    // Part 1: IsLettuceMercenary → false（普通 MINION 不会走这里）
    if (this.IsLettuceMercenary())
    {
        if (entity != null) { text = entity.GetCardTextInHand(); }
        else if (this.m_showUICardText) { text = this.m_UICardText; }
    }
    // Part 2: m_showUICardText=true → 跳过整段
    if (!this.m_showUICardText && string.IsNullOrEmpty(text))
    {
        // 正常 EntityDef 路径——被跳过了！
        text = this.m_entityDef.GetCardTextInHand();
    }
    return text;  // → null
}
```

离线模式下 `this.m_entity` 为 null（没有游戏中的 live entity），`IsLettuceMercenary()` 返回 false → Part 1 不命中。Part 2 因 `!m_showUICardText` 为 false 被整段跳过。`text` 保持 null。

#### 第三步：null text 影响渲染

`UpdatePowersText()` 将 null text 应用到 `m_powersTextMesh`。虽然不会直接崩溃，但改变了卡图渲染的内部状态，导致 `TakeObjectSnapshot` 最终返回 null。

### 已知受影响的卡

| cardID | dbf_id | tag_218 | 基线 | cardText 覆盖 | 备注 |
|--------|--------|:---:|:---:|:---:|------|
| TSC_052t | 72597 | 1 | ✅ | ❌ | builder 23，tag_200=92 |
| DAL_431t | 52812 | 1 | ✅ | ❌ | builder 23，覆盖后失败 |

> **2026-06-24 更新**：TSC_052t 基线此前标记为 ❌（TakeObjectSnapshot null），AlphaTool 加入就绪等待（改动 4）后基线可正常渲染。cardText 覆盖失败的原因也已重新定位：不是 mercenary role 路径，而是 Actor.ShowImpl 中的 `string.Format` 遇 `{某张牌}` 抛 FormatException（见第 5 节）。

### 判定方法

1. 查 `tag_218`（mercenary role）：`≥ 1` 即为高风险
2. 查 `tag_202`（cardType）：必须为 4（MINION）
3. Player.log 中 `CreateActor SUCCESS` 存在但 `SavePNG` 不存在 → 确认为此问题

### DB 中的分布

全 DB 中 tag_218≥1 的 MINION 卡数量有限。不是每张都会失败——取决于具体卡牌的资产配置。

---

## 3. autoexport 时序导致的失败

### 现象

`-autoexport` 模式下 HERO（cardType 3）、BG_TRINKET（44）、PET（45）三种类型在游戏未完全初始化时渲染 → `CreateActor` 抛 `NullReferenceException`（HERO）或 `TakeObjectSnapshot` 返回 null（BG_TRINKET）。

**手动模式**（游戏完全初始化后点击"导入JSON"）下这些卡全部正常。

### 根因

`AlphaTool.Start()` 中 `-autoexport` 触发 `ImportJsonSelectAndRun()` 时，Unity 的 `CardDefSpecialEvent` 等系统尚未初始化完毕，asset bundle 未完全加载。

### 已修复

AlphaTool 模板的 `ImportJsonSelectAndRun()` 开头已加入：
```csharp
yield return new WaitForSecondsRealtime(2f);
while (!DefLoader.Get().HasLoadedEntityDefs())
    yield return null;
```

`-export-delay N` 命令行参数可调整初始等待秒数（默认 2）。

---

## 4. CardTextBuilder 裸调 `string.Format`

### 现象

当 `change_card.json` 的 `cardText` 覆盖值包含 `{某张牌}` 等非数字花括号时，如果该卡的 CardTextBuilder 内部直接使用 `string.Format`（而非 `TextUtils.TryFormat`），会抛 `FormatException`——`{某张牌}` 不是合法的格式占位符。

### TryFormat 的保护机制

`TextUtils.TransformCardText` 是大多数 builder 的最终步骤（`ForceHangulTurbo` 类型的 builder 除外）：

```csharp
// TextUtils.cs:149
public static string TransformCardText(string text, ...)
{
    string text2 = DoesStringRequireTransformation(text)
        ? TransformCardTextImpl(text, parameters) : text;
    ...
}
// TextUtils.cs:304
private static bool DoesStringRequireTransformation(string text)
{
    return text.Contains("$") || text.Contains("#");
}
```

关键：只检测 `$` 和 `#`——不含这两个字符的文本原样返回，根本不进 `TransformCardTextImpl` 的 format 流程。即使进入，内部也是用 `TryFormat`（catch `FormatException` 后返回原文）。

**因此，通过 `TransformCardText` 的 builder（大多数）天然安全。**

### 已知不用 TryFormat 的 builder

以下 builder 在 `TransformCardText` **之外**直接调用 `string.Format`，如果文本含 `{非数字}` 会崩：

| Builder | Type | 格式化代码 | 触发条件 |
|---------|:---:|------|------|
| PrimordialWand | 4, 5 | `string.Format(text, entity.GetTag(TAG_SCRIPT_DATA_NUM_1) + 1)` | cardText 含非数字花括号 |
| Zombeast | 14, 15 | `string.Format(rawText, arg, arg2)` | cardText 含非数字花括号 |
| ReferenceScriptDataNum1CardDBID | 30 | `string.Format(cardRecord.TargetArrowText, arg)` | cardText 含非数字花括号 |
| SpellAbsorb | 37 | `string.Format(alternateText, entity2.GetName())` | cardText 含非数字花括号 |
| AltTextSdn1Sdn2EntityPower | 38 | `string.Format(text, text3, text4)` | cardText 含非数字花括号 |

这 5 个 builder 覆盖了 **7 个 CardTextBuilderType**（types 4, 5, 14, 15, 30, 37, 38）。给这些类型的卡设 `cardText: "{某张牌}"` → `FormatException` → 协程 foreach 循环终止 → 后续条目全被跳过。

### 安全区

`card_text` 表中 `{某张牌}` / `{额外效果}` 等命名花括号占位符在其余 **38 个 builder type** 上安全使用（2026-06-23 全量调查：40/41 通过，唯一例外是 builder 45 的 card-specific 缺资产问题）。

---

## 5. Actor.ShowImpl 遇命名花括号 → FormatException（2026-06-24 新发现）

### 现象

builder type 23 的 MINION 卡，cardText 覆盖后 `export=True changed=True` 但无 PNG。Player.log 无 `TakeObjectSnapshot null` 日志，但有 `FormatException: Input string was not in a correct format`。

### 根因

**与第 4 节不同**——FormatException 不是来自 CardTextBuilder，而是来自 `Actor` 组件初始化。堆栈：

```
AlphaTool:RenderAndSave(...)
Actor.ShowImpl()
Actor.Init()
Actor.Start()
```

游戏引擎在 Actor 初始化时对卡牌文本调用了 `string.Format`。当 cardText 被覆盖为 Python 管道的离线渲染结果（含 `{某张牌}` 命名占位符）时，`string.Format` 无法解析 `{某` 开头的格式项 → `FormatException`。

**为什么基线没问题**：基线走 builder 23 正常路径，builder 在游戏内根据 tag 值替换 `{0}`/`{1}` 为实际卡名（「火球术」等），产出的文本不含花括号。Actor 拿到的文本始终是无花括号的。

**为什么只影响 MINION**：ENCHANTMENT（cardType=6）不走 `CreateActor` 的 MINION 渲染路径，Actor 初始化流程不同。实测 type 23 的 ENCHANTMENT 卡（REV_828e、CATA_563e2）cardText 覆盖正常。

### 已知受影响的卡（2026-06-24 实测）

6 张 type 23 MINION 卡，cardText 覆盖全挂，brace 转义全修：

| cardID | dbf_id | builder_type | tag_218 | cardText | `{{}}` 转义 |
|--------|--------|:---:|:---:|:---:|:---:|
| DAL_431t | 52812 | 23 | 1 | ❌ | ✅ |
| TSC_052t | 72597 | 23 | 1 | ❌ | ✅ |
| TOY_504t | 103125 | 23 | 1 | ❌ | ✅ |
| EDR_271t | 117400 | 23 | 0 | ❌ | ✅ |
| TIME_704t | 122590 | 23 | 1 | ❌ | ✅ |
| MEND_046t | 130722 | 23 | 1 | ❌ | ✅ |

### 修复方案

cardText 中的命名花括号 `{某张牌}` 需要在写入 JSON 前转义为 `{{某张牌}}`。C# 的 `string.Format` 中 `{{` → `{`、`}}` → `}`，转义后的文本经过 `string.Format` 后恢复为单花括号。

正则：`\{([^0-9}][^}]*)\}` → `{$0}`（匹配不以数字开头的花括号内容，跳过 `{0}`/`{1}` 等合法格式占位符）。

### 与 text_builder_type 覆盖的关系

曾尝试在 AlphaTool 中通过 `text_builder_type: 0` 把 builder 改为 DEFAULT（直出文本不处理），期望绕过问题。实测无效——因为 FormatException 发生在 Actor 层面，不经过 CardTextBuilder。且对 MEND_046t 还有反效果（escape + text_builder_type=0 反而不产出 PNG）。
