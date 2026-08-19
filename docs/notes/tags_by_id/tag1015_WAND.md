# WAND (1015)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 1 record (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

WAND 是一个关键词标记，用于标识武器卡牌具有"魔杖"属性。客户端中的唯一消费代码在 InputManager 的点击处理逻辑中：当玩家点击己方战场上的武器时，若该武器拥有 WAND tag **且该武器本身不是有效操作目标**（`!IsValidOption`），点击行为被重定向为点击英雄——即触发英雄攻击目标选择，而非武器本身的交互。重定向仅在武器本身没有可直接执行的有效操作时发生；若武器已有合法目标（如可以攻击的随从），则不会触发此重定向。

该 tag 同时注册在 KEYWORD_TEXT.json 中（`GLOBAL_KEYWORD_WAND`），用于在卡牌 UI 上显示"魔杖"关键词文本。

写入方未在客户端代码中找到——推测由服务端通过卡牌数据下发。

### 值的来源

服务端设置。CARD_TAG 中无记录，说明该 tag 未通过 dbf card 配置下发，可能由服务端 power 脚本或 aura 动态赋予。

### 生命周期

对局中由服务端控制。客户端只读取，不写入。

## 代码引用

### InputManager.cs — `HandleClickOnCardInBattlefield()` / 点击处理（行：3347）
```csharp
if (clickedEntity.IsWeapon() && clickedEntity.HasTag(GAME_TAG.WAND) 
    && clickedEntity.IsControlledByLocalUser() 
    && !this.m_gameState.IsValidOption(clickedEntity, null))
{
    this.HandleClickOnCardInBattlefield(
        this.m_gameState.GetFriendlySidePlayer().GetHero(), true);
    return;
}
```
当玩家点击一个拥有 WAND tag 的己方武器、且该武器本身不是有效操作目标时，点击被重定向到己方英雄。效果上等同于直接点击英雄进行攻击。这个逻辑位于战场点击处理的武器分支中，在星舰/发射台特殊处理之前。

### GAME_TAG.cs — 枚举定义（行：1397）
```csharp
WAND = 1015,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LAUNCHPAD | 3563 | 同代码块相邻：星舰发射台点击特殊处理，与 WAND 的武器点击重定向逻辑并列（都在战场点击处理的武器/特殊实体分支中） |
| TWINSPELL | 1193 | 同属关键词体系：GAME_TAG.cs 中紧邻 WAND 定义，同为 KEYWORD_TEXT 注册的关键词 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 普通武器——点击执行常规武器交互 |
| 1 | 魔杖武器——点击行为重定向为英雄攻击目标选择 |
