# STARSHIP (3555)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 58 records (CARD_TAG.json 57 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 57 cards
> 🔵 客户端可验证

## 机制

STARSHIP 是"星舰"关键词的标记 tag。卡牌拥有此 tag 时，被识别为星舰组件（Starship Piece）——死亡后其属性值和效果会累积到玩家的星舰上，星舰发射时继承这些累积值。

客户端两处消费代码：(1) `EntityBase.IsStarship()` 方法将此 tag 作为实体类型判断依据；(2) `InputManager` 在触控模式下处理子选项卡片时，检查父卡是否有 STARSHIP tag——若有则抑制子选项 UI 显示（`flag3 = false`），因为星舰组件不需要展示子选项面板。

写入方在客户端代码中未出现——tag 值 1 通过 CARD_TAG dbf 表静态配置在卡牌上。所有 57 条记录值均为 1，说明此 tag 是纯布尔标记。其中 49 条为 isReferenceTag（通过引用系统间接引用），8 条为直接 tag。

## 代码引用

### EntityBase.cs — `IsStarship()`（行：424）
```csharp
// Token: 0x06013070 RID: 77936 RVA: 0x0011B11A File Offset: 0x0011931A
public bool IsStarship()
{
	return this.GetTag(GAME_TAG.STARSHIP) != 0;
}
```
实体类型判断方法——通过 GetTag 读取 STARSHIP 值，非零则视为星舰组件实体。

### EntityBase.cs — 相邻方法上下文（行：416-431）
```csharp
// Token: 0x0601306F RID: 77935 RVA: 0x0011B10A File Offset: 0x0011930A
public bool IsLaunchpad()
{
	return this.GetTag(GAME_TAG.LAUNCHPAD) != 0;
}

// Token: 0x06013070 RID: 77936 RVA: 0x0011B11A File Offset: 0x0011931A
public bool IsStarship()
{
	return this.GetTag(GAME_TAG.STARSHIP) != 0;
}

// Token: 0x06013071 RID: 77937 RVA: 0x0011B12A File Offset: 0x0011932A
public bool IsStarshipLaunchAbility()
{
	return this.GetTag(GAME_TAG.TAG_LAUNCHPAD_ABILITY) != 0;
}
```
IsStarship、IsLaunchpad、IsStarshipLaunchAbility 三个方法并列，属于同一类型判断体系。

### InputManager.cs — 子选项处理（行：957-964）
```csharp
bool flag2 = this.m_universalInputManager.IsTouchMode() && this.m_gameState.IsInTargetMode();
ChoiceCardMgr choiceCardMgr = ChoiceCardMgr.Get();
Card subOptionParentCard = choiceCardMgr.GetSubOptionParentCard();
bool flag3 = subOptionParentCard != null;
if (subOptionParentCard != null && subOptionParentCard.GetEntity().HasTag(GAME_TAG.STARSHIP))
{
	flag3 = false;
}
```
在触控模式下处理鼠标左键抬起事件时，获取当前子选项的父卡。如果父卡实体是星舰（HasTag STARSHIP），将 `flag3` 设为 false——阻止星舰组件的子选项 UI 面板显示（`flag3` 后续控制子选项卡片的渲染逻辑）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STARSHIP_PIECE | 3568 | 星舰组件标记——标记哪些卡牌死亡后属性计入星舰 |
| LAUNCHPAD | 3563 | 发射台标记——IsLaunchpad() 与 IsStarship() 并列，同为实体类型判断 |
| TAG_LAUNCHPAD_ABILITY | 3628 | 星舰发射技能标记——IsStarshipLaunchAbility() 与 IsStarship() 并列 |
| STARSHIP_LAUNCH_COST_DISCOUNT | 3640 | 星舰发射费用减免——控制发射星舰时的法力消耗折扣 |
| IS_RELAUNCHED_STARSHIP | 4030 | 再次发射标记——标记已重新发射过的星舰 |
| STARSHIP_LAUNCH_TRIGGER | 4013 | 星舰发射触发——控制发射时的触发效果 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不是星舰（默认） |
| 1 | 是星舰——所有 57 条 CARD_TAG 记录均为 1 |

## dbf 数据

CARD_TAG 中 57 条记录，值全为 1。其中 49 条 isReferenceTag=1（通过 tag 引用系统间接关联卡牌），8 条 isReferenceTag=0（直接写在卡牌 CARD_TAG 中）。KEYWORD_TEXT 中有 1 条记录（m_ID=323），定义关键词文本键名 `GLOBAL_KEYWORD_STARSHIP`，英文文本 "Starship"，中文文本 "星舰"。
