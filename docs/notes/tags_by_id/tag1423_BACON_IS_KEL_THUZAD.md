# BACON_IS_KEL_THUZAD (1423)

## 机制

此 tag 标记一个英雄实体为战棋中的"克尔苏加德"（Kel'Thuzad）英雄。克尔苏加德在战棋中扮演特殊角色——他是"落单玩家"的常驻对手（当存活玩家数为奇数时，落单玩家对阵克尔苏加德）。

三个消费场景：
1. **ActorNames.cs 英雄 prefab 选择**：若英雄携带此 tag 或 BACON_PLAYER_RESULTS_HERO_OVERRIDE，使用特殊的英雄卡牌 prefab（`Card_Play_Bacon_Hero.prefab`）。
2. **Entity.cs 英雄设置**：当 tag 值变为 1 且实体为英雄时，将其设为控制者的英雄；若同时有 BACON_IS_KEL_THUZAD，通过 PlayerLeaderboardManager 将其注册为"奇兵对手英雄"（`SetOddManOutOpponentHero`）。
3. **PlayerLeaderboardManager**（间接）：被注册为奇兵对手后，在排行榜上以特殊方式显示。

### 值的来源

CARD_TAG 中有 2 条记录（cardIds 59194, 105946），均值为 1。此 tag 在 dbf 中预设，属于卡牌静态属性。在运行时也可能由服务端设置。

### 生命周期

卡牌定义中预设（dbf）。对局中实体加载时即生效。是实体的静态属性，对局中不变。

## 代码引用

### ActorNames.cs — 英雄 prefab 选择（行：444-448）
```csharp
case TAG_CARDTYPE.HERO:
{
    if (entityBase.HasTag(GAME_TAG.BACON_IS_KEL_THUZAD) || entityBase.HasTag(GAME_TAG.BACON_PLAYER_RESULTS_HERO_OVERRIDE))
    {
        return "Card_Play_Bacon_Hero.prefab:227eb40f91281fa429c48c8a730c982f";
    }
```
若英雄是克尔苏加德或结果覆盖英雄，使用特殊的英雄卡牌 prefab，区别于普通战棋英雄。

### Entity.cs — 英雄设置与奇兵注册（行：835-844）
```csharp
if (change.newValue == 1)
{
    if (base.IsHero())
    {
        this.GetController().SetHero(this);
        if (base.HasTag(GAME_TAG.BACON_IS_KEL_THUZAD))
        {
            PlayerLeaderboardManager.Get().SetOddManOutOpponentHero(this);
        }
    }
```
当英雄 tag 变更到值 1 时：设为控制者的英雄；若同时是克尔苏加德，向排行榜管理器注册为奇兵对手。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PLAYER_RESULTS_HERO_OVERRIDE | 1349 | 并列检查——同样触发特殊 hero prefab |
| BACON_ODD_PLAYER_OUT | 1415 | 相关——克尔苏加德是落单玩家的常驻对手 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或未设置 | 不是克尔苏加德英雄 |
| 1 | 是克尔苏加德英雄 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | cardIds 59194 和 105946 分别对应哪两张具体卡牌 | CARD_TAG 仅返回 cardId 数值，名称需查 CARD 表 | 可进一步关联 CARD.json 获取卡牌名称 |
