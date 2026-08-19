# BACON_TEAMMATE_BONUS_MINION_DAMAGE_LAST_COMBAT (3492)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

此 tag 标记玩家在上回合战斗中是否享受了队友随从的额外伤害加成。当队友的随从在战斗中存活并对敌方造成伤害时，系统会将该玩家的此 tag 设为非零值。

在双打教学模式（Duos Popup Tutorial）中，客户端读取此 tag 来决定是否播放"额外伤害"教学弹窗。如果该 tag 值为 0（上回合无队友额外伤害），则跳过教学弹窗；非零时才展示教学提示，告知玩家队友的随从造成了额外伤害。

值的写入方未在客户端代码中。推测由服务端在每回合战斗结算后设置，反映上回合队友额外伤害的存在与否。此 tag 仅用于 UI/教学展示，不直接影响游戏逻辑。

## 代码引用

### DuosPopupTutorial.cs — `PlayBonusDamageTutorial()`（行：330）
```csharp
private IEnumerator PlayBonusDamageTutorial(Player.Side winningSide)
{
	if (GameState.Get().GetPlayerBySide(winningSide).GetTag(GAME_TAG.BACON_TEAMMATE_BONUS_MINION_DAMAGE_LAST_COMBAT) == 0)
	{
		yield break;
	}
	Card lastCard = ZoneMgr.Get().FindZoneOfType<ZonePlay>(winningSide).GetLastCard();
	if (lastCard == null)
	{
		yield break;
	}
	Vector3 position = lastCard.transform.position;
	this.PlayDuosTutorialPopup(DuosPopupTutorial.DUOS_TUTORIALS.BONUS_DAMAGE, position, Notification.PopUpArrowDirection.Down, "GAMEPLAY_BACON_DUO_BONUS_DAMAGE_TUTORIAL", null);
	GameState.Get().SetBusy(true);
	Options.Get().SetBool(Option.BG_DUOS_TUTORIAL_PLAYED_BONUS_DAMAGE, true);
	yield return new WaitForSeconds(5f);
	GameState.Get().SetBusy(false);
```

读取 GetTag 值（行 330），若为 0 则直接 return 跳过教学弹窗。非零时定位最后打出的卡牌位置，弹出额外伤害教学提示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_DUOS_TUTORIAL_PLAYED_BONUS_DAMAGE | Option 枚举 | 同一方法中设置的教学记录标记，防止重复播放 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 上回合无队友额外伤害（跳过教学弹窗） |
| 非零 | 上回合有队友额外伤害（播放教学弹窗） |

值仅用于零/非零判断，具体数值含义未在客户端代码中暴露。
