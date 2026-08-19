# MARK_OF_EVIL (994)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> `_query_dbf_tag.py` → 32 records (CARD_TAG.json, KEYWORD_TEXT.json, SUBSET_RULE.json) | `_query_card_tag.py` → 30 cards

GAME_TAG.cs 中 `MARK_OF_EVIL = 994` 和 `EVILZUG = 994` 指向同一 ID——`EVILZUG` 是游戏内关键词的内部名称（KEYWORD_TEXT noteDesc="Lackey"，即"跟班"）。

## 机制

MARK_OF_EVIL（游戏内对应"跟班/Lackey"系统）是一个追踪跟班相关状态的 tag。在炉石的"暗影崛起"扩展中，多张卡牌会生成 1/1 的跟班随从，每种跟班有不同的战吼效果。客户端在 `Player.OnTagChanged()` 中监听此 tag 的变化，当值发生变化时调用 `GetOrCreateMarkOfEvilCounter().OnMarksChanged(change.newValue)` 更新跟班相关计数器的 UI 显示。

### 值的来源

dbf 中 30 张卡牌通过 CARD_TAG 设置此 tag（全部 value=1），其中 23 条为 `isReferenceTag`——说明值主要来自 dbf 静态配置。推测实际运行时计数器值由服务端根据玩家获得的跟班种类动态管理。KEYWORD_TEXT 提供 `GLOBAL_KEYWORD_EVILZUG` / `GLOBAL_KEYWORD_EVILZUG_TEXT` 本地化文本，noteDesc="Lackey"。SUBSET_RULE 中有一条规则将其作为卡牌子集筛选条件。

### 生命周期

卡牌设计时在 dbf 中配置为引用 tag。对局中服务端根据跟班获取情况动态更新实际计数器值（具体值范围由服务端控制，客户端仅响应变更），客户端在每次值变化时更新 UI。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：283）
```csharp
MARK_OF_EVIL = 994,
```
同一文件中 `EVILZUG = 994`（行：1415）指向同一 ID。

### Player.cs — `OnTagChanged()`（行：1266-1274）

enum_only 引用——在 tag 变更处理分支中，当 MARK_OF_EVIL 的值变化时，触发跟班计数器的 UI 更新。

```csharp
if (tag <= GAME_TAG.WHIZBANG_DECK_ID)
{
	if (tag <= GAME_TAG.MARK_OF_EVIL)
	{
		if (tag != GAME_TAG.HERO_POWER_DISABLED)
		{
			if (tag != GAME_TAG.MARK_OF_EVIL)
			{
				return;
			}
			this.GetOrCreateMarkOfEvilCounter().OnMarksChanged(change.newValue);
			return;
		}
		// ... HERO_POWER_DISABLED handling
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EVILZUG | — | 同上 tag（994），GAME_TAG.cs 中 EVILZUG 和 MARK_OF_EVIL 指向同一 ID |

## 值语义

**类型**：数值（计数器）

dbf 中全部 30 条记录 value=1（静态配置）。运行时值由服务端管理，客户端代码仅展示 `change.newValue` 的变化——具体值范围和含义由服务端决定，客户端未暴露。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 30 | 全部 value=1（布尔开启）；23 条 isReferenceTag，0 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_EVILZUG` → `GLOBAL_KEYWORD_EVILZUG_TEXT`，noteDesc="Lackey" |
| SUBSET_RULE | 1 | subsetId 1603，规则类型 1，按 tagId=994 min/max=1 筛选 |
