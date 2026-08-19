# CARDRACE (200)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 6 files, 8 call sites
> `_query_dbf_tag.py` → 7002 records | `_query_card_tag.py` → 6933 cards

## 机制

CARDRACE 是卡牌的种族标记，值为 `TAG_RACE` 枚举。决定随从的种族归属（野兽、龙、鱼人等），在客户端代码中用于种族判定（HasRace、GetRaces）和卡牌文本中的种族关键词显示。种族协同效果的触发和发现池的种族过滤（推测）由服务端基于此 tag 判断，未在当前代码引用中展示。

实体的种族信息通过 `EntityBase.GetRaces()` 获取——这是一个缓存方法，读取 CARDRACE 作为主种族来源。当 CARDRACE 不为 0 时，将值转为 `TAG_RACE` 枚举加入种族列表；当 CARDRACE == 26（ALL）时，直接返回（表示该实体属于所有种族）。随后遍历 `CardRaceDbfRecord` 检查实体的其他种族 tag（通过 `HasTag((GAME_TAG)cardRaceDbfRecord.IsRaceTag)` 判断）。

`Entity.HasRace(TAG_RACE race)` 用于检查实体是否属于某特定种族：先取当前实体的 CARDRACE，如果为 ALL（且目标种族不是 INVALID）则返回 true；否则检查 `GetRaces()` 列表中是否包含该种族。

CARDRACE == 26（ALL）有特殊语义：表示"全种族"——这种实体不属于任何单一特定种族，而是在种族判定中被视为所有种族。

### 值的来源

值由 dbf 静态配置（每张随从卡牌的 CARD_TAG 中预设 TAG_RACE 枚举值）。运行时 `SetTag` 仅在 CreditsDisplay 出现——制作人名单展示中将某卡牌 CARDRACE 设为 PIRATE。正常对局中写入由服务端控制，客户端代码未展示运行时改变 CARDRACE 的场景。

### 生命周期

卡牌创建时从 dbf 读取初始值（静态），正常对局中不变。PlayMakerUtils 将 CARDRACE 列为例外——`CanPlaymakerGetTag` 明确返回 `false` 当 tag 为 CARDRACE 时，说明此 tag 不通过 PlayMaker 系统暴露。

## 代码引用

### EntityBase.cs — `GetRaces()`（行：1095-1099）

```csharp
this.m_entityRaces = new List<TAG_RACE>();
if (this.GetTag(GAME_TAG.CARDRACE) != 0)
{
    this.m_entityRaces.Add((TAG_RACE)this.GetTag(GAME_TAG.CARDRACE));
}
if (this.GetTag(GAME_TAG.CARDRACE) == 26)
{
    return this.m_entityRaces;
}
foreach (CardRaceDbfRecord cardRaceDbfRecord in GameDbf.CardRace.GetRecords())
{
    if (this.HasTag((GAME_TAG)cardRaceDbfRecord.IsRaceTag))
    ...
```

种族获取的核心方法。CARDRACE 作为主种族来源加入列表。值 26（ALL）时提前返回，不再遍历 CardRaceDbf 检查额外种族 tag。

### Entity.cs — `HasRace()`（行：1596）

```csharp
public bool HasRace(TAG_RACE race)
{
    return ((base.HasTag(GAME_TAG.CARDRACE) ? base.GetTag<TAG_RACE>(GAME_TAG.CARDRACE) : this.GetEntityDef().GetTag<TAG_RACE>(GAME_TAG.CARDRACE)) == TAG_RACE.ALL && race != TAG_RACE.INVALID) || base.GetRaces().Contains(race);
}
```

种族判断方法。先从实体取 CARDRACE（若无则回退到 EntityDef），若为 ALL 且目标种族非 INVALID 则匹配；否则检查 `GetRaces()` 列表。

### Tags.cs — switch 分支（行：48）

```csharp
case GAME_TAG.CARDRACE:
    goto IL_17E;
case GAME_TAG.FACTION:
    goto IL_167;
case GAME_TAG.CARDTYPE:
    goto IL_116;
```

在 tag 处理 switch 中，CARDRACE 被引导到特定处理逻辑 `IL_17E`。具体处理内容在 IL 级别，C# 源码中不可直接阅读。

### Card.cs — tag 比较逻辑（行：3059）

```csharp
if (tag == GAME_TAG.CARDRACE)
{
    goto IL_7C9;
}
```

在 Card 类中，CARDRACE 作为特殊 tag 被单独检查并跳转到专用处理逻辑。

### CreditsDisplay.cs — 制作人名单（行：331）

```csharp
bool flag = entityDef.GetCardId() == "CRED_10";
if (flag)
{
    entityDef.SetTag<TAG_RACE>(GAME_TAG.CARDRACE, TAG_RACE.PIRATE);
}
```

制作人名单展示中，特定卡牌（CRED_10）的 CARDRACE 被强制设为 PIRATE。这是客户端代码中唯一展示 SetTag for CARDRACE 的位置——纯展示用途，非对局逻辑。

### PlayMakerUtils.cs — 例外标记（行：9）

```csharp
public static bool CanPlaymakerGetTag(GAME_TAG tag)
{
    return tag != GAME_TAG.CARDRACE;
}
```

PlayMaker 系统显式将 CARDRACE 排除在可查询 tag 之外。说明种族信息不应通过 PlayMaker action 暴露。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 6933 | 所有有种族的卡牌 |
| SUBSET_RULE | 69 | 种族过滤子集规则 |

CARD_TAG 中 CARDRACE 值对应 `TAG_RACE` 枚举。高频值：

| 值 | TAG_RACE | 记录数 | 说明 |
|----|----------|--------|------|
| 20 | BEAST | 1319 | 野兽，最多 |
| 11 | DEMON | 902 | 恶魔 |
| 18 | DRAGON | 714 | 龙 |
| 17 | MECHANICAL | 666 | 机械 |
| 24 | PIRATE | 640 | 海盗 |
| 14 | MURLOC | 396 | 鱼人 |
| 15 | DEMON (?) | — | 见下方枚举表 |
| 23 | NAGA | 309 | 纳迦 |
| 92 | NAGA? | 327 | 见枚举表（值 92 对应 NAGA） |
| 21 | TOTEM | 69 | 图腾 |
| 26 | ALL | 73 | 全种族 |
| 43 | QUILBOAR | 187 | 野猪人 |
| 93 | OLDGOD | 58 | 古神 |

详细的 CARD_TAG 值分布由 `_query_card_tag.py 200 --all` 获取。

## 值语义

**类型**：枚举（TAG_RACE）

TAG_RACE 枚举定义（来自 `TAG_RACE.cs`）：

| 枚举值 | TAG_RACE | 说明 |
|--------|----------|------|
| 0 | INVALID | 无种族 |
| 1 | BLOODELF | 血精灵 |
| 2 | DRAENEI | 德莱尼 |
| 3 | DWARF | 矮人 |
| 4 | GNOME | 侏儒 |
| 5 | GOBLIN | 地精 |
| 6 | HUMAN | 人类 |
| 7 | NIGHTELF | 暗夜精灵 |
| 8 | ORC | 兽人 |
| 9 | TAUREN | 牛头人 |
| 10 | TROLL | 巨魔 |
| 11 | UNDEAD | 亡灵 |
| 12 | WORGEN | 狼人 |
| 13 | GOBLIN2 | 地精2 |
| 14 | MURLOC | 鱼人 |
| 15 | DEMON | 恶魔 |
| 16 | SCOURGE | 天灾 |
| 17 | MECHANICAL | 机械 |
| 18 | ELEMENTAL | 元素 |
| 19 | OGRE | 食人魔 |
| 20 | BEAST | 野兽 |
| 21 | TOTEM | 图腾 |
| 22 | NERUBIAN | 蛛魔 |
| 23 | PIRATE | 海盗 |
| 24 | DRAGON | 龙 |
| 25 | BLANK | 空白 |
| 26 | ALL | 全种族（代码验证：GetRaces 中 CARDRACE==26 直接返回，HasRace 中 ALL 匹配任何非 INVALID 种族） |
| 38 | EGG | 蛋 |
| 43 | QUILBOAR | 野猪人 |
| 80 | CENTAUR | 半人马 |
| 81 | FURBOLG | 熊怪（推测，枚举值隐式递增） |
| 83 | HIGHELF | 高等精灵 |
| 84 | TREANT | 树人（推测，枚举值隐式递增） |
| 85 | OWLKIN | 枭兽（推测，枚举值隐式递增） |
| 88 | HALFORC | 半兽人 |
| 89 | LOCK | 术士（推测，枚举值隐式递增） |
| 92 | NAGA | 纳迦 |
| 93 | OLDGOD | 古神 |
| 94 | PANDAREN | 熊猫人（推测，枚举值隐式递增） |
| 95 | GRONN | 戈隆（推测，枚举值隐式递增） |
| 96 | CELESTIAL | 星灵（推测，枚举值隐式递增） |
| 97 | GNOLL | 豺狼人（推测，枚举值隐式递增） |
| 98 | GOLEM | 魔像（推测，枚举值隐式递增） |
| 99 | HARPY | 鹰身人（推测，枚举值隐式递增） |
| 100 | VULPERA | 狐人（推测，枚举值隐式递增） |

注意：隐式递增枚举值的具体对应关系在 TAG_RACE.cs 中无显式 `= N` 标注，此处按枚举顺序逐项推断。

**CARDRACE == 26（ALL）的特殊语义**：代码中明确展示了 ALL 值的行为——`GetRaces()` 中提前返回不做额外种族检查；`HasRace()` 中匹配任何非 INVALID 目标种族。这确认了 ALL 是"全种族"标记而非独立种族。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDTYPE | 202 | Tags.cs 同一 switch 中相邻分支；GameDbfIndex 中并列配置 |
| RARITY | 203 | Tags.cs 同一 switch 中紧随其后 |
| FACTION | 201 | Tags.cs 同一 switch 中相邻分支 |
| CLASS | 199 | Tags.cs 同一 switch 中并列处理 |
| CARD_SET | 183 | 同为卡牌基础属性（dbf 静态配置） |
| IsRaceTag (动态) | — | CardRaceDbfRecord 中的 IsRaceTag 字段——实体的次要种族通过此字段对应的 tag 判定，与 CARDRACE 主种族互补 |
