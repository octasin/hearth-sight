# LETTUCE_KEYWORD_ROOT (2220)

## 机制

此 tag 是**关键词引用 tag**（`m_isReferenceTag=1`）——它标记那些卡牌文本中提到了"定身"（Root）关键词的卡牌。tag 本身不控制定身的游戏逻辑，仅用于建立卡牌文本与关键词 tooltip 之间的引用关系。

"定身"（Root）是佣兵战纪（Mercenaries）模式中的限制效果：被定身的角色无法攻击（"Rooted characters can't Attack."）。

dbf 中 26 张拥有此 tag 的卡牌均为佣兵技能或装备（noteMiniGuid 前缀为 `LETL` / `LT23` / `LT24`，分别对应佣兵基础赛季、佣兵第三季、佣兵第四季），其卡牌文本中引用了 `<b>Root</b>` 关键词。

关键词渲染的完整客户端链路如下：

1. **加载阶段** — `EntityDef.LoadTagFromDBF_SetTags()`（`EntityDef.cs` 行 316）：遍历 CARD_TAG 表，对于 `isReferenceTag=true` 的记录调用 `SetReferencedTag(2220, 1)`，值存入 `m_referencedTags` TagMap。因为 `isPowerKeywordTag=false`，不会额外调用 `SetTag()`，所以此 tag 不在 entity 的常规 tag 集合中。
2. **关键词面板触发** — `TooltipPanelManager.SetupKeywordPanelIfNecessary()`（`TooltipPanelManager.cs` 行 1500）：当卡牌被查看时，遍历卡牌的关键词 tag 列表（列表来源：**未确认**——关键词 tag 列表如何产生、是否由引用 tag 驱动，客户端代码未完整追踪）。
3. **tag 值查询** — `TooltipPanelManager.GetEntityTagValuesForKeywordPanel()`（`TooltipPanelManager.cs` 行 1452）：依次检查 `HasTag(2220)` → false（不在常规 tag 中）和 `HasReferencedTag(2220)` → true → `GetReferencedTag(2220)` 得到 `referenceTagValue=1`。
4. **文本查找** — `GameStrings.GetKeywordTextRecord()`（`GameStrings.cs` 行 310）：`GameDbf.KeywordText.GetRecord(r => r.Tag == 2220)` 查 KEYWORD_TEXT.json，然后 `GameStrings.GetKeywordName()` 取显示名 "Root"、`GameStrings.GetRefKeywordTextKey()` 取 ref 文本 "Rooted characters can't Attack."。

### 值的来源

dbf 静态数据。`CARD_TAG` 表中 26 条记录，全部为 `m_tagValue=1`、`m_isReferenceTag=1`、`m_isPowerKeywordTag=0`。所有拥有此 tag 的卡牌 noteMiniGuid 前缀均为 `LETL` / `LT23` / `LT24`（佣兵技能/装备——LETL 为佣兵基础赛季，LT23 和 LT24 为后续赛季标识）。

### 生命周期

此 tag 的完整生命周期均在客户端完成，不涉及服务端：

- **加载**：`EntityDef.LoadTagFromDBF_SetTags()` 从 dbf 读取 CARD_TAG 记录，存入 entity 的 `m_referencedTags`（引用 tag 集合）。
- **读取**：`TooltipPanelManager.GetEntityTagValuesForKeywordPanel()` 在渲染关键词 tooltip 时通过 `HasReferencedTag()` / `GetReferencedTag()` 读取。
- **变化**：作为静态引用标记，此 tag 在客户端对局中不会被修改。其值始终为 dbf 中定义的 1。
- **对局中被覆盖**：**未确认**。服务端是否在运行时修改此 tag 值，客户端代码无法验证。从客户端角度看，它仅作为一次加载的静态数据存在。

## 代码引用

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索 `LETTUCE_KEYWORD_ROOT` 和 tag ID `2220`（排除 IL 元数据 token `0x040008AC` / `0x060008AC`），客户端未找到 `HasTag` / `GetTag` / `SetTag` 调用。

### GAME_TAG.cs — 枚举定义（行：853）
```csharp
LETTUCE_KEYWORD_ROOT,
```
枚举成员，位于 `LETTUCE_KEYWORD_CRITICAL_DAMAGE = 2219`（行 851）之后，`LETTUCE_ALLIANCE = 2279`（行 855）之前。tag ID 由枚举顺序隐式赋值（2220）。

### EntityDef.cs — 引用 tag 加载（`LoadTagFromDBF_SetTags()`，行：316–339）
```csharp
private bool LoadTagFromDBF_SetTags(List<CardTagDbfRecord> tags)
{
    foreach (CardTagDbfRecord cardTagDbfRecord in tags)
    {
        if (cardTagDbfRecord.IsReferenceTag)
        {
            this.SetReferencedTag(cardTagDbfRecord.TagId, cardTagDbfRecord.TagValue);
            if (cardTagDbfRecord.IsPowerKeywordTag)
            {
                base.SetTag(cardTagDbfRecord.TagId, cardTagDbfRecord.TagValue);
            }
        }
        else
        {
            base.SetTag(cardTagDbfRecord.TagId, cardTagDbfRecord.TagValue);
        }
    }
    return true;
}
```
此方法是引用 tag 的入口点。对于 tag 2220（`isReferenceTag=true`, `isPowerKeywordTag=false`），仅执行 `SetReferencedTag(2220, 1)`，不写入常规 tag 集合。

### EntityDef.cs — 引用 tag 存取（行：49–57）
```csharp
public override int GetReferencedTag(int tag)
{
    return this.m_referencedTags.GetTag(tag);
}

public void SetReferencedTag(int tag, int val)
{
    this.m_referencedTags.SetTag(tag, val);
}
```

### EntityBase.cs — 引用 tag 查询（行：134–136）
```csharp
public bool HasReferencedTag(GAME_TAG enumTag)
{
    return this.GetReferencedTag(enumTag) > 0;
}
```

### TooltipPanelManager.cs — 关键词 tag 值获取（`GetEntityTagValuesForKeywordPanel()`，行：1452–1472）
```csharp
private void GetEntityTagValuesForKeywordPanel(EntityBase entityInfo, GAME_TAG tag,
    out int tagValue, out int referenceTagValue)
{
    tagValue = 0;
    if (entityInfo.HasTag(tag))
    {
        tagValue = entityInfo.GetTag(tag);
    }
    else if (entityInfo.HasCachedTagForDormant(tag))
    {
        tagValue = entityInfo.GetCachedTagForDormant(tag);
    }
    referenceTagValue = 0;
    if (entityInfo.HasReferencedTag(tag))
    {
        referenceTagValue = entityInfo.GetReferencedTag(tag);
    }
    // ... dynamic keyword fallback (DYNAMIC_KEYWORD1/2)
}
```
对于 tag 2220：`HasTag(2220)` → false（isPowerKeywordTag=0），`HasReferencedTag(2220)` → true → `referenceTagValue=1`。

### TooltipPanelManager.cs — 通用关键词面板（`SetupKeywordPanelIfNecessary()` 尾部，行：2026–2034）
```csharp
// ... 跳过所有特殊 case（Blood Gem、Bacon、TITAN、EXCAVATE 等）...
else
{
    if (num2 != 0 && GameStrings.HasRefKeywordText(tag))
    {
        this.SetupKeywordRefPanel(tag);
        return true;
    }
    this.SetupKeywordPanel(tag);
    return true;
}
```
对于 tag 2220：`num2=1`（referenceTagValue），且 `HasRefKeywordText(2220)` 为 true（KEYWORD_TEXT.json 的 `m_refText` 非空），最终调用 `SetupKeywordRefPanel(2220)`。

### TooltipPanelManager.cs — 关键词 ref 面板（行：2059–2064）
```csharp
private void SetupKeywordRefPanel(GAME_TAG tag)
{
    string keywordName = GameStrings.GetKeywordName(tag);
    string description = GameStrings.Get(GameStrings.GetRefKeywordTextKey(tag));
    this.SetupTooltipPanel(keywordName, description);
}
```

### GameStrings.cs — 关键词文本表查询（行：310–313, 323–331, 362–389）
```csharp
// 查 KEYWORD_TEXT 表
private static KeywordTextDbfRecord GetKeywordTextRecord(GAME_TAG tag)
{
    return GameDbf.KeywordText.GetRecord((KeywordTextDbfRecord r) => r.Tag == (int)tag);
}

// 取关键词显示名
public static string GetKeywordName(GAME_TAG tag)
{
    KeywordTextDbfRecord keywordTextRecord = GameStrings.GetKeywordTextRecord(tag);
    if (keywordTextRecord == null || keywordTextRecord.Name == null) return "UNKNOWN";
    return GameStrings.Get(GameStrings.GetModeSpecificKey(keywordTextRecord.Name));
}

// 检查是否有 ref 文本
public static bool HasRefKeywordText(GAME_TAG tag)
{
    KeywordTextDbfRecord keywordTextRecord = GameStrings.GetKeywordTextRecord(tag);
    return keywordTextRecord != null && !string.IsNullOrEmpty(keywordTextRecord.RefText);
}

// 取 ref 文本 key
public static string GetRefKeywordTextKey(GAME_TAG tag)
{
    KeywordTextDbfRecord keywordTextRecord = GameStrings.GetKeywordTextRecord(tag);
    if (keywordTextRecord == null || keywordTextRecord.RefText == null) return "UNKNOWN";
    return GameStrings.GetModeSpecificKey(keywordTextRecord.RefText);
}
```

### KEYWORD_TEXT.json — 关键词映射（行：553–564）
```json
{
  "m_ID": 225,
  "m_noteDesc": "Root\n",
  "m_tagId": 2220,
  "m_name": "GLOBAL_KEYWORD_ROOT",
  "m_text": "GLOBAL_KEYWORD_ROOT_TEXT",
  "m_refText": "GLOBAL_KEYWORD_ROOT_TEXT",
  "m_collectionText": "GLOBAL_KEYWORD_ROOT_TEXT",
  "m_isCollectionOnly": 0,
  "m_autoAddSearchableToken": 0,
  "m_tooltipInitOrder": 113000
}
```

对应 Strings 文本（`enUS/GLOBAL.txt` 行 1678–1679）：
- `GLOBAL_KEYWORD_ROOT` = "Root"
- `GLOBAL_KEYWORD_ROOT_TEXT` = "Rooted characters can't Attack."

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_KEYWORD_ATTACK | 2159 | 同为佣兵关键词引用 tag（`m_isReferenceTag=1`），用途相同。客户端 C# 搜索确认：仅 `GAME_TAG.cs` 枚举定义，无 `HasTag` / `GetTag` / `SetTag` 调用 |
| LETTUCE_KEYWORD_SPELL_COMBO | 2160 | 同上。客户端 C# 搜索确认：仅 `GAME_TAG.cs` 枚举定义 |
| LETTUCE_KEYWORD_CRITICAL_DAMAGE | 2219 | 同上。客户端 C# 搜索确认：仅 `GAME_TAG.cs` 枚举定义，无消费代码 |
| LETTUCE_KEYWORD_HEALING_POWER | 2434 | 同上。客户端 C# 搜索确认：仅 `GAME_TAG.cs` 枚举定义 |
| LETTUCE_KEYWORD_SILENCE | 2631 | 同上。客户端 C# 搜索确认：仅 `GAME_TAG.cs` 枚举定义 |

以上 5 个 tag 的消费代码验证方法与本 tag 相同：在 Assembly-CSharp 全量 .cs 文件中分别搜索 `HasTag.*{tagId}` / `GetTag.*{tagId}` / `SetTag.*{tagId}` / tag 枚举名，均仅有 `GAME_TAG.cs` 中的枚举定义，无运行时读写调用。

这些 tag 与 LETTUCE_KEYWORD_ROOT 属于同一模式：均为 `m_isReferenceTag=1` 的佣兵关键词引用 tag，通过 `EntityDef.SetReferencedTag()` → `TooltipPanelManager.HasReferencedTag()` → `KeywordTextDbfRecord` / `GameStrings` 链路渲染 tooltip。

## 值语义

**类型**：布尔（关键词引用标记）

26 条 `CARD_TAG` 记录均为 `m_tagValue=1`。作为 `m_isReferenceTag=1` 的关键词引用 tag，值=1 表示"此卡文本引用了该关键词"；无记录的卡牌表示"未引用该关键词"。在 26 条记录的范围内未观察到 `m_tagValue=0` 的记录——未引用此关键词的卡牌不写入 CARD_TAG。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 定身效果的实际游戏逻辑（如何阻止攻击、持续回合数、是否可被驱散等） | 服务端逻辑——客户端 C# 无此 tag 的运行时行为消费代码 | 关键词文本 "Rooted characters can't Attack."（被定身的角色无法攻击） |
| 2 | 此 tag 在服务端是否被运行时动态修改 | 服务端逻辑不可得 | 客户端所有 26 条记录均为 `m_tagValue=1`，仅作为 `SetReferencedTag` 加载一次 |
| 3 | `SetupKeywordPanelIfNecessary` 中关键词 tag 列表的来源——TooltipPanelManager 从何处获取需要显示关键词的 tag 列表、是否由引用 tag 驱动 | 客户端 C# 中未追踪到完整调用链（关键词 tag 列表的生成逻辑不在 TooltipPanelManager 内部） | KEYWORD_TEXT.json 记录了 `m_tooltipInitOrder`；TooltipPanelManager 通过 `HasReferencedTag` 读取此 tag |
| 4 | noteMiniGuid 前缀 LETL / LT23 / LT24 的精确含义（各自对应哪个游戏版本 / 卡包） | dbf 中无 card_set 字段直接映射，前缀命名规范未在客户端代码中明确定义 | LETL=Lettuce 基础赛季（3100 张卡），LT23=第三季（1113 张卡），LT24=第四季（1134 张卡） |
