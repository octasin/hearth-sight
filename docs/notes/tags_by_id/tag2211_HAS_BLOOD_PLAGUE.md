# HAS_BLOOD_PLAGUE (2211)

## 机制

死亡骑士"瘟疫"体系的内部标记 tag。HAS_BLOOD_PLAGUE 与 HAS_FROST_PLAGUE (2212)、HAS_UNHOLY_PLAGUE (2213) 三 tag 并列，分别对应鲜血、冰霜、邪恶三种瘟疫类型。

### 来自 dbf 的证据（可验证）

以下事实来自 dbf 静态表，不依赖推测：

- **鲜血瘟疫是一张 token 牌**：`CARD.json` 中存在 ID 为 101924 的 "Blood Plague" 卡牌（MiniGuid: `TTN_450t`），卡牌描述为：「<b>抽到时施放</b> 受到 2 点伤害。为敌方英雄恢复 2 点生命值。」
- **token 牌带 CASTS_WHEN_DRAWN**：在 `CARD_TAG.json` 中，该卡牌静态携带 tag 1077 (CASTS_WHEN_DRAWN) = 1，即"抽到时自动施放"机制。
- **其他 DK 卡牌负责生成瘟疫**：Distressed Kvaldir (97269) 的亡语："将两个随机瘟疫洗入你对手的牌库"；Helya (97683) 的战吼："将全部三种瘟疫洗入你对手的牌库"。
- **三种瘟疫 token 均存在**：Frost Plague (101928, TTN_450t3) 和 Unholy Plague (101927, TTN_450t2) 在 dbf 中也是独立 token 牌，结构相同。

以上可确认：鲜血瘟疫是一张独立的 token 牌，由其他 DK 卡牌创建并洗入对方牌库，抽到后通过 CASTS_WHEN_DRAWN 自动施放。

### HAS_BLOOD_PLAGUE tag 的角色

HAS_BLOOD_PLAGUE (2211) 在 dbf 静态表 `CARD_TAG.json` 中没有任何卡牌携带——包括 101924 鲜血瘟疫 token 牌本身。这意味着此 tag 完全由服务端在运行时动态设置。«未确认：以下为合理推断，非源码验证»

- tag 名 `HAS_BLOOD_PLAGUE`（has = 拥有/携带）暗示它是一个布尔标记，标注某实体"携带鲜血瘟疫"。
- 最可能的用途：服务端在鲜血瘟疫 token 牌被洗入牌库时在其上设置此 tag，用于区分瘟疫类型、供 Helya 的"瘟疫不终结"效果追踪、或在抽牌触发后标记该瘟疫已结算。
- 客户端 C# 中除 `GAME_TAG.cs` 枚举定义外无任何引用，因此该 tag 的实际读写逻辑全部在服务端。

**未确认的细节**：
- tag 具体设置在什么实体上（瘟疫 token 牌？对手英雄？双方玩家 aura？）——客户端无代码可查。
- 被标记的牌因回手、弃置等 zone 变迁后 tag 是否保留——未知。
- 效果触发后 tag 是被服务端显式清除，还是仅因 token 牌离开牌库而不再有意义——未知。关于分析方向：若此 tag 服务于 Helya 的"瘟疫不终结"效果，则触发后 tag 可能不会被清除，以便记录"此瘟疫已触发过但仍在循环"。

### 值的来源

服务端运行时设置。客户端 C# 中无 HasTag/GetTag/SetTag 调用，dbf 静态表 `CARD_TAG.json` 中无任何卡牌携带此 tag。

### 生命周期

- **设置时机**（推断）：服务端处理 DK 卡牌效果（如 Distressed Kvaldir 亡语、Helya 战吼），将瘟疫 token 牌洗入对方牌库时设置。
- **读取时机**（推断）：服务端在对手抽到瘟疫 token 牌及结算效果时检查此 tag。
- **是否会变化**：服务端逻辑不可见。«未确认» 客户端无代码可判断 tag 是否会被覆盖、清除或在 zone 变迁后保留。

## 代码引用

### 搜索范围声明

在 `GAME_TAG.cs` 之外，对 Assembly-CSharp 的 4093 个 .cs 文件中搜索 `HAS_BLOOD_PLAGUE` 字符串和 `= 2211` tag ID，客户端未找到 HasTag/GetTag/SetTag 调用。全部逻辑在服务端处理。

对 `PLAGUE` 关键词在 GAME_TAG.cs 中全局搜索，仅命中 HAS_BLOOD_PLAGUE / HAS_FROST_PLAGUE / HAS_UNHOLY_PLAGUE 三个 tag，无其他瘟疫体系相关 tag。

### GAME_TAG.cs — 枚举定义（行：493-497）

```csharp
// Token: 0x04010A6C RID: 68204
HAS_BLOOD_PLAGUE = 2211,
// Token: 0x04010A6D RID: 68205
HAS_FROST_PLAGUE,
// Token: 0x04010A6E RID: 68206
HAS_UNHOLY_PLAGUE,
```

客户端 C# 中唯一的引用点。三个瘟疫 tag 连续定义，ID 依次为 2211、2212、2213。HAS_FROST_PLAGUE 和 HAS_UNHOLY_PLAGUE 未显式指定 ID，按 C# 枚举规则自动递增。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAS_FROST_PLAGUE | 2212 | 同系列——冰霜瘟疫，三瘟疫 tag 枚举连续定义 |
| HAS_UNHOLY_PLAGUE | 2213 | 同系列——邪恶瘟疫，三瘟疫 tag 枚举连续定义 |
| CASTS_WHEN_DRAWN | 1077 | 瘟疫 token 牌静态携带此 tag，实现"抽到时施放"效果——是该体系的触发机制 |

### 关联卡牌

以下 dbf 卡牌构成瘟疫体系，用于理解 HAS_BLOOD_PLAGUE 的运行上下文：

| 卡牌 | dbf ID | 角色 |
|------|--------|------|
| Distressed Kvaldir | 97269 | 亡语：将两个随机瘟疫洗入对手牌库 |
| Helya | 97683 | 战吼：将全部三种瘟疫洗入对手牌库，且瘟疫不终结 |
| Blood Plague | 101924 | 鲜血瘟疫 token，抽到时对抽牌者造成 2 点伤害、为敌方英雄恢复 2 点生命值 |
| Frost Plague | 101928 | 冰霜瘟疫 token，抽到时造成 2 点伤害、下张牌费用 +1 |
| Unholy Plague | 101927 | 邪恶瘟疫 token，抽到时造成 2 点伤害、为对手召唤 2/2 亡灵 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未标记 |
| 1 | 已标记——服务端据此判断实体携带鲜血瘟疫 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 具体设置在什么实体上（token 牌 / 英雄 / aura） | 服务端逻辑 | 三种可能性各有不同的机制含义 |
| 2 | 被标记实体经历 zone 变迁（回手、弃置）后 tag 是否保留 | 服务端逻辑 | 无客户端代码可观测 |
| 3 | 效果触发后 tag 被服务端显式清除还是自然失效 | 服务端逻辑 | 若服务于 Helya "瘟疫不终结"效果，则可能不被清除 |
| 4 | 三个瘟疫 tag 能否同时存在于同一实体上 | 服务端逻辑 | 若 Helya 一次性洗入三种瘟疫，三个 tag 需同时为 1 |
| 5 | Helya 的"瘟疫不终结"是否确实通过此 tag 实现 | 服务端逻辑 | 纯推测——Helya 效果可能通过其他机制（如修改 token 牌行为）实现 |
| 6 | 为什么需要此 tag（卡牌 ID 已能区分瘟疫类型） | 设计意图 | tag 可能服务于跨 zone 追踪或效果叠加场景 |

## 补充说明

- 在 `Strings/` 的 14 个 locale 中均未找到 `BLOOD_PLAGUE` 对应此 tag 的文本条目。作为内部标记 tag，没有本地化字符串属于正常情况。
- 对 Assembly-CSharp 中 `PLAGUE` 关键词的全局搜索仅命中 GAME_TAG.cs 中的三个枚举项，未发现其他瘟疫体系相关 tag、方法或类。
