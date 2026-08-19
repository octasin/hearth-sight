# EMPOWER_WARRIOR (1268)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 1 records (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

EMPOWER_WARRIOR 是 Empower 关键词的职业变体 tag，用于战士职业。客户端代码中仅作为 tooltip 关键词的查找键——`GetEmpowerTagByClass()` 根据职业枚举返回对应的 EMPOWER_* tag，TooltipPanelManager 据此渲染"祈求"（Invoke）关键词提示面板。

从客户端代码模式推测，这是一个纯视觉标记：tag 值由 dbf KEYWORD_TEXT 配置关键词文本，客户端不读取/写入此 tag 的实体值。服务端如何使用——是单值标记还是有更多逻辑——客户端代码未暴露。

## 代码引用

### TooltipPanelManager.cs — `GetEmpowerTagByClass()`（行：2342）

```csharp
private GAME_TAG GetEmpowerTagByClass(TAG_CLASS tagClass)
{
    GAME_TAG result = GAME_TAG.EMPOWER;
    switch (tagClass)
    {
    case TAG_CLASS.PRIEST:
        result = GAME_TAG.EMPOWER_PRIEST;
        break;
    case TAG_CLASS.ROGUE:
        result = GAME_TAG.EMPOWER_ROGUE;
        break;
    case TAG_CLASS.SHAMAN:
        result = GAME_TAG.EMPOWER_SHAMAN;
        break;
    case TAG_CLASS.WARLOCK:
        result = GAME_TAG.EMPOWER_WARLOCK;
        break;
    case TAG_CLASS.WARRIOR:
        result = GAME_TAG.EMPOWER_WARRIOR;
        break;
    }
    return result;
}
```

`GetEmpowerTagByClass()` 将 `TAG_CLASS.WARRIOR` 映射到 `GAME_TAG.EMPOWER_WARRIOR`。返回的 tag 用于查找对应职业的 Empower 关键词 tooltip 配置。若未匹配到具体职业（如 DRUID、MAGE 等非 Empower 职业），回退到 `GAME_TAG.EMPOWER`（通用 Empower）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | m_tagId=1268, m_name=GLOBAL_KEYWORD_EMPOWER_WARRIOR, m_noteDesc="Invoke: Warrior", m_tooltipInitOrder=4 |

仅 KEYWORD_TEXT 一条记录——此 tag 在 dbf 中仅作为关键词文本的引用键，无 CARD_TAG 记录。

## 值语义

**类型**：推测为布尔标记。客户端代码中仅作为 tooltip 查找键，不读取实体 tag 值。值由服务端控制，客户端未暴露具体取值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EMPOWER | 1263 | 同函数中的默认值——非 Empower 专用职业（如 DRUID、MAGE）回退到此通用 tag |
| EMPOWER_PRIEST | 1264 | 同 switch 中的相邻分支——EMPOWER 的牧师职业变体 |
| EMPOWER_ROGUE | 1265 | 同 switch 中的相邻分支——EMPOWER 的潜行者职业变体 |
| EMPOWER_SHAMAN | 1266 | 同 switch 中的相邻分支——EMPOWER 的萨满职业变体 |
| EMPOWER_WARLOCK | 1267 | 同 switch 中的相邻分支——EMPOWER 的术士职业变体 |
