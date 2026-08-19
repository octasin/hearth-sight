# HAS_FROST_PLAGUE (2212)

## 机制

死亡骑士"瘟疫"体系的内部标记 tag。与 HAS_BLOOD_PLAGUE (2211)、HAS_UNHOLY_PLAGUE (2213) 并列，三 tag 在 `GAME_TAG.cs` 中连续定义，分别对应冰霜、鲜血、邪恶三种瘟疫类型。

从 dbf 可以确认三种瘟疫 token 牌确实存在——Frost Plague (101928, TTN_450t3)、Blood Plague (101924, TTN_450t)、Unholy Plague (101927, TTN_450t2)——三者均为独立卡牌，静态携带 CASTS_WHEN_DRAWN (1077) = 1 以实现"抽到时施放"。Distressed Kvaldir (97269) 和 Helya (97683) 负责将瘟疫洗入对手牌库。

然而，HAS_FROST_PLAGUE 的具体运行时功能无法从客户端代码验证。此 tag 在客户端中除 `GAME_TAG.cs` 枚举定义外无任何 HasTag/GetTag/SetTag 调用，dbf 静态表 `CARD_TAG.json` 中无任何卡牌（包括冰霜瘟疫 token 牌本身）携带此 tag。tag 的所有行为均在服务端。«未确认»

tag 名称 `HAS_FROST_PLAGUE`（has = 拥有/携带）暗示它是一个布尔标记，标注某实体"携带冰霜瘟疫"。但 tag 的设计意图存在疑问：三种瘟疫 token 牌已有各自独立的 dbf ID（101924/101927/101928），卡牌 ID 本身即可区分瘟疫类型；三个并列的布尔 tag（而非单个枚举 tag）的设计暗示它们可被独立设置/清除，但具体服务于何种机制未经确认。详见「未确认汇总」#4、#5。

### 值的来源

服务端运行时动态设置。客户端 C# 中无 HasTag/GetTag/SetTag 调用，dbf 静态表 `CARD_TAG.json` 中无任何卡牌携带此 tag。

### 生命周期

服务端逻辑不可见，以下均无法从客户端代码验证。«未确认»

- **设置时机**：未知。被标记实体未知（token 牌、英雄、aura 均有可能）。
- **读取时机**：未知。CASTS_WHEN_DRAWN (1077) 已处理瘟疫 token 牌的"抽到时施放"，此 tag 在何种时机被读取以驱动何种额外逻辑，客户端无法观测。
- **是否会变化**：未知。tag 值是否会被覆盖、清除，或在被标记实体经历 zone 变迁（回手、弃置）后保留，均无法确认。

## 代码引用

### 搜索范围声明

在 Assembly-CSharp 的 4093 个 .cs 文件中：

- 搜索 `HAS_FROST_PLAGUE` 字符串：仅在 `GAME_TAG.cs` 中命中（枚举定义，1 处）。
- 搜索 tag ID `= 2212`：无相关命中——`2212` 数字出现在无关文件的 IL 哈希值 `2212797563U`（`GIL_Dungeon_Boss_38h.cs` 等）和 `ScenarioDbId.cs` 的 `ICC_04_SINDRAGOSA = 2212` 中，均非 tag 引用。
- 搜索 `PLAGUE` 关键词：命中 4 处——`GAME_TAG.cs` 中三个瘟疫 tag（HAS_BLOOD_PLAGUE / HAS_FROST_PLAGUE / HAS_UNHOLY_PLAGUE），以及 `WingDbId.cs` 中的 `NAXX_PLAGUE`（纳克萨玛斯冒险模式"瘟疫区" wing ID，与 DK 瘟疫体系无关）。

客户端未找到 HasTag/GetTag/SetTag 调用。全部逻辑在服务端。

### GAME_TAG.cs — 枚举定义（行：493-497）

```csharp
// Token: 0x04010A6C RID: 68204
HAS_BLOOD_PLAGUE = 2211,
// Token: 0x04010A6D RID: 68205
HAS_FROST_PLAGUE,
// Token: 0x04010A6E RID: 68206
HAS_UNHOLY_PLAGUE,
```

客户端 C# 中唯一的引用点。三个瘟疫 tag 连续定义，ID 依次为 2211、2212、2213。HAS_FROST_PLAGUE 和 HAS_UNHOLY_PLAGUE 未显式指定 ID，按 C# 枚举规则自动递增（即 2212、2213）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAS_BLOOD_PLAGUE | 2211 | 同系列——鲜血瘟疫，三瘟疫 tag 枚举连续定义 |
| HAS_UNHOLY_PLAGUE | 2213 | 同系列——邪恶瘟疫，三瘟疫 tag 枚举连续定义 |
| CASTS_WHEN_DRAWN | 1077 | 瘟疫 token 牌静态携带此 tag，实现"抽到时施放"——是该体系的触发机制，与 HAS_FROST_PLAGUE 各自独立 |

### 关联卡牌

以下 dbf 卡牌构成瘟疫体系，用于理解 HAS_FROST_PLAGUE 的运行上下文：

| 卡牌 | dbf ID | 角色 |
|------|--------|------|
| Distressed Kvaldir | 97269 | 亡语：将两个随机瘟疫洗入对手牌库 |
| Helya | 97683 | 战吼：将全部三种瘟疫洗入对手牌库，且瘟疫不终结 |
| Blood Plague | 101924 | 鲜血瘟疫 token，抽到时造成 2 点伤害、为敌方英雄恢复 2 点生命值 |
| Frost Plague | 101928 | 冰霜瘟疫 token，抽到时造成 2 点伤害、下张牌费用 +1（最高 10） |
| Unholy Plague | 101927 | 邪恶瘟疫 token，抽到时造成 2 点伤害、为对手召唤 2/2 亡灵 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未标记 |
| 1 | 实体携带冰霜瘟疫（具体行为由服务端逻辑决定）«未确认» |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 具体设置在什么实体上（token 牌 / 英雄 / aura） | 服务端逻辑 | tag 名 `HAS_FROST_PLAGUE` 暗示标记某个"拥有"冰霜瘟疫的实体，但具体是哪种实体类型无法从客户端判断 |
| 2 | 被标记实体经历 zone 变迁（回手、弃置）后 tag 是否保留 | 服务端逻辑 | 无客户端代码可观测 |
| 3 | 效果触发后 tag 被服务端显式清除还是自然失效 | 服务端逻辑 | 取决于 tag 的设计目的——若仅标记"牌库中有瘟疫"则可能持续存在，若标记"此次抽牌已结算"则可能触发后清除 |
| 4 | 为什么需要此 tag——三种瘟疫 token 牌已有独立 dbf ID 可区分类型 | 设计意图 | 三并列布尔 tag（而非单个枚举 tag）的设计暗示它们可被独立设置/清除，可能服务于跨 zone 追踪或效果叠加场景。纯推测 |
| 5 | tag 的具体运行时功能——服务端在什么时机读取此 tag、读取后执行什么逻辑 | 服务端逻辑 | CASTS_WHEN_DRAWN (1077) 已处理"抽到时施放"，此 tag 驱动何种额外行为未知 |
| 6 | Helya 的"瘟疫不终结"效果是否通过此 tag 实现 | 服务端逻辑 | 纯推测——Helya 效果可能通过其他机制（如修改 token 牌行为）实现，也可能完全与此 tag 无关 |

## 补充说明

- 在 `Strings/` 的 14 个 locale 目录中，按 tag ID (2212) 和关键词 `FROST_PLAGUE` 分别搜索，均未找到对应此 tag 的文本条目。作为内部标记 tag，没有本地化字符串属于正常情况。
- 对 Assembly-CSharp 全部 4093 个 .cs 文件中搜索 `PLAGUE` 关键词，除 `GAME_TAG.cs` 中的三个瘟疫 tag 枚举项外，仅在 `WingDbId.cs` 中额外命中 `NAXX_PLAGUE`（纳克萨玛斯冒险模式"瘟疫区" wing ID，与 DK 瘟疫体系无关）。除此之外，客户端无任何其他瘟疫体系相关 tag、方法或类。
