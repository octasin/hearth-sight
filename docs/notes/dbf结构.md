# dbf 结构

`dbf.unity3d` 是炉石的主要数据文件（卡牌核心数据全部在此），基于 Unity AssetBundle 格式，使用 [UnityPy](https://github.com/K0lb3/UnityPy) 读取。

> 以下 Python 代码仅为访问示意，非 parser 规范。

## 文件名与历史

- 名字大概是 **db_format** 的缩写（推测，无官方出处）。
- 历史上曾按语言切分为多个文件（如 `dbf_zhcn.unity3d`），文件内多语言的组织形式与现在不同；
  后来的版本合并为单一 `dbf.unity3d`（多语言内嵌为 14 locale 的 LocString）。
- 曾为本仓前身编写过同时兼容两种格式的读取代码，因可维护性过差放弃——现行代码只针对单文件格式。
  约束: "不兼容语言切分版"成立于"只处理当前游戏安装"这一前提；backups/ 各版本快照均为
  单文件格式，若将来要读更早的历史存档，需重开此题。

## Unity bundle 头与版本清零（36.2.0 起）

文件头 `UnityFS … 5.x.x <引擎版本串>`。**36.2.0（2026-08-05）起引擎版本串被
清零为 `0.0.0`**，UnityPy 无法自动检测版本（`UnityVersionFallbackError`），
需要 fallback（backups 四快照实测：36.0.0 / 36.0.3 头部为 `2022.3.62f2`，
36.2.0 / 36.2.2 为 `0.0.0`）。清零是**全 bundle 的**——texture 等
非 dbf bundle 同样触发 fallback 警告（2026-08-22 实测，见
unitypy-textures.md）。

版本清零的来历，按证据分层：

- **官方实锤**：36.2 补丁说明写明 "Hearthstone has been upgraded to a newer
  version of Unity"（playhearthstone.com 博客 24290432）——引擎升级与头部
  清零同补丁发生；官方未公布具体 Unity 版本号。
- **社区说法（未经官方证实）**："新版是 Unity 6" 来自社区转述；本仓
  `src/infra/dbf.py` `_env()` 写死的 `FALLBACK_UNITY_VERSION = "6000.3.1111"`
  是"拿 Unity 6 系版本号试到可用"的实用值，**不等于**游戏实际引擎版本。
  fallback 只在无法自动检测时生效，对带版本号的旧 bundle 无影响。

## EventMap

事件 ID 与事件名称的映射表。

### 访问示例

```python
env = UnityPy.load(dbf_path)
EVENT_MAP = env.container["Assets/Game/DBF-Asset/EventMap.asset"].read_typetree()
event_map = {
    v: k for k, v in zip(EVENT_MAP['m_Keys'], EVENT_MAP['m_Values'])
}
```

### 原始结构（EventMap）

```json
{
    "m_Keys":   ["always", ...],
    "m_Values": [203, ...]
}
```

### 反转后（event_map）

```json
{
    "203": "always",
    ...
}
```

`m_Keys` 为事件名称（字符串），`m_Values` 为事件 ID（整数），一一对应。反转后以 ID 为键便于查询。

---

## CARD

卡牌数据。`Records` 是一个列表 `[{...}, {...}, ...]`，其中每个元素（dict）为一张卡牌。

### 访问示例

```python
env = UnityPy.load(dbf_path)
CARD = env.container["Assets/Game/DBF-Asset/CARD.asset"].read_typetree()["Records"]
```

### 列表元素结构

```json
{
    "m_ID": 67633,
    "m_noteMiniGuid": "BOM_001",
    "m_textInHand": {
        "m_locValues": [
            "<b>Taunt</b>",
            ...
        ],
        "m_locId": 2745755
    },
    "m_gameplayEvent": -1,
    "m_craftingEvent": -1,
    "m_goldenCraftingEvent": -1,
    "m_signatureCraftingEvent": -1,
    "m_diamondCraftingEvent": -1,
    "m_suggestionWeight": 0,
    "m_changeVersion": 0,
    "m_name": {
        "m_locValues": [
            "Golem Guard",
            ...
        ],
        "m_locId": 2745754
    },
    "m_flavorText": {
        "m_locValues": [
            "Rust in peace.",
            ...
        ],
        "m_locId": 2745756
    },
    "m_howToGetCard": {
        "m_locValues": ["", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        "m_locId": 0
    },
    "m_howToGetGoldCard": {
        "m_locValues": ["", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        "m_locId": 0
    },
    "m_howToGetSignatureCard": {
        "m_locValues": ["", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        "m_locId": 0
    },
    "m_howToGetDiamondCard": {
        "m_locValues": ["", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        "m_locId": 0
    },
    "m_targetArrowText": {
        "m_locValues": ["", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        "m_locId": 0
    },
    "m_artistName": "",
    "m_signatureArtistName": "",
    "m_shortName": {
        "m_locValues": ["", "", "", "", "", "", "", "", "", "", "", "", "", ""],
        "m_locId": 0
    },
    "m_creditsCardName": "",
    "m_featuredCardsEvent": -1,
    "m_battlegroundsActiveEvent": 203,
    "m_battlegroundsEarlyAccessEvent": 164,
    "m_battlegroundsEveryGameEvent": 164,
    "m_cardTextBuilderType": 0,
    "m_watermarkTextureOverride": ""
}
```

> 多语言字段的 `m_locValues` 内容较长，以 `...` 省略，完整内容见原始数据。

### 字段类型

每条卡牌记录由若干字段组成，按值形态分为三类：

#### 1. 字符串字段

值为普通字符串，直接使用。

示例：`"m_noteMiniGuid": "BOM_001"`

#### 2. 多语言字段（LocString）

值为一个包含 `m_locValues` 列表的对象，列表顺序对应以下 14 种语言：

| 索引 | 语言代码 | 语言     |
|------|----------|----------|
| 0    | enUS     | 英语     |
| 1    | deDE     | 德语     |
| 2    | esES     | 西班牙语 |
| 3    | esMX     | 西语（墨）|
| 4    | frFR     | 法语     |
| 5    | itIT     | 意大利语 |
| 6    | jaJP     | 日语     |
| 7    | koKR     | 韩语     |
| 8    | plPL     | 波兰语   |
| 9    | ptBR     | 葡萄牙语 |
| 10   | ruRU     | 俄语     |
| 11   | thTH     | 泰语     |
| 12   | zhCN     | 简体中文 |
| 13   | zhTW     | 繁体中文 |

示例：`"m_name": {"m_locValues": ["Golem Guard", "Golemwache", ...], "m_locId": 2745754}`

其中 `m_locId` 字段无效，可忽略。

#### 3. 数字字段

值为整数，分两种：

- **以 `Event` 结尾**：值为事件 ID，需通过 `event_map` 转换为事件名称。值为 `-1` 表示"无事件"。
- **不以 `Event` 结尾**：普通数值，直接使用。

示例：
- Event 字段：`"m_battlegroundsActiveEvent": 203` → 查 `event_map[203]` 得 `"always"`
- 普通字段：`"m_suggestionWeight": 0`、`"m_cardTextBuilderType": 0`

## CARD_SET_TIMING

卡牌与系列的关联表。服务器通过推送事件（Event）来控制每张卡牌当前归属于哪个系列。`Records` 是一个列表，每个元素对应一条记录。

### 访问示例

```python
env = UnityPy.load(dbf_path)
CARD_SET_TIMING = env.container["Assets/Game/DBF-Asset/CARD_SET_TIMING.asset"].read_typetree()['Records']
```

### 列表元素结构

```json
{
    "m_ID": 0,
    "m_cardId": 67495,
    "m_cardSetId": 18,
    "m_eventTimingEvent": 203
}
```

### 字段说明

- **`m_ID`** — 记录 ID（整数）
- **`m_cardId`** — 对应 `CARD` 表中的 `m_ID`（整数）
- **`m_cardSetId`** — 卡牌所属系列 ID（整数）
- **`m_eventTimingEvent`** — 事件 ID（整数），需通过 `event_map` 转换为字符串

### 使用规则

服务器通过推送事件来切换卡牌的所属系列。对于同一个 `m_cardId`，表中可能有多条记录，对应不同的事件：

- **一条记录**：该卡牌始终属于同一系列，`m_eventTimingEvent` 转换后为 `"always"`，直接使用。
- **两条记录**：该卡牌在某个时间点发生了系列变更（如年度轮换）。`m_eventTimingEvent` 转换后分别以 `pre`（变更前系列）和 `post`（变更后系列）开头，只需保留 `post` 那条。

  例如卡牌被轮换转入 CORE 系列时：

  | m_cardId | m_cardSetId | m_eventTimingEvent（转换后） |
  |----------|-------------|---------------------------|
  | 100      | 2           | `pre_set_rotation_2024`   |
  | 100      | 1635        | `post_set_rotation_2024`  |

  服务器在轮换时间点先推送 `pre_` 事件维持旧归属，再推送 `post_` 事件切换到新归属。取 `post` 记录即为当前生效的系列。

最终从该表获取 `{m_cardId: m_cardSetId}` 的映射关系，即每张卡牌当前所属的系列。

---

## CARD_TAG

卡牌的属性标签表。每张卡牌对应多条记录，每条记录描述一个标签的值。`Records` 是一个列表，每个元素对应一条标签记录。

### 访问示例

```python
env = UnityPy.load(dbf_path)
CARD_TAG = env.container["Assets/Game/DBF-Asset/CARD_TAG.asset"].read_typetree()['Records']
```

### 列表元素结构

```json
{
    "m_ID": 0,
    "m_cardId": 67495,
    "m_tagId": 199,
    "m_tagValue": 3,
    "m_isReferenceTag": 0,
    "m_isPowerKeywordTag": 0
}
```

### 字段说明

- **`m_ID`** — 记录 ID（整数）
- **`m_cardId`** — 对应 `CARD` 表中的 `m_ID`（整数）
- **`m_tagId`** — 标签 ID（整数），具体含义需人工标注，无公开的官方枚举表
- **`m_tagValue`** — 标签值（整数），含义取决于具体的标签
- **`m_isReferenceTag`** — 引用标记（0/1），为 1 时表示该标签为引用
- **`m_isPowerKeywordTag`** — 强度关键词标记（0/1），为 1 时表示该标签为强度关键词。实际作用：`m_isPowerKeywordTag == 1` 或 `m_isReferenceTag == 0` 时，该标签视为关键字（keyword）；仅当 `m_isPowerKeywordTag == 0` 且 `m_isReferenceTag == 1` 时为纯引用，不视为关键字

### 标签值形态

TAG 系统较复杂，`m_tagValue` 的语义取决于对应的 `m_tagId`，目前没有公开的完整枚举表，通常做法是每次版本更新后人工标注。按值的形态大致分为以下几类：

#### 标量值

数值直接表达含义。如 tag 48 为费用，值为 10 表示 10 费。注意：查不到对应 tag 时通常表示值为 0（但也可能是该卡牌本身不需要表达此属性）。

#### 布尔值

`m_tagValue` 为 `0` 或 `1`，表达是/否。如"可收藏"即是一个 bool 型 tag。

#### 枚举值

`m_tagValue` 对应一个枚举表。如 tag 199 为职业，`0` = 恶魔猎手、`1` = 德鲁伊等。

#### 组合表达

某些属性需要多个 tag 聚合才能完整表达。例如随从类型（种族）：
- 一个枚举型 tag 控制第一种族
- 多个 bool 型 tag 分别控制是否属于第二种族

此外还有表达 `deckId`、`subsetId` 等用途的 tag。

### dll 读取语义（GetTag / HasTag）

dll 侧两个通道（tag / ref_tag）读取语义完全同构，均经 `TagMap.GetTag`（`TryGetValue`
缺省 0）返回 int——**"未设置"与"设为 0"不可区分**；`HasTag` / `HasReferencedTag` =
`Get > 0`，形式上值 ≤ 0 视同无此 tag——但实际与 `!= 0` 无差别：tag 值从未为负
（dll 侧 `TagValue` 类型为 int，负值可表达；活库 card_tag 全版本 3200 万行，
origin_value/value/ref_value 三列负值均为 0 行）。因此加载逻辑 `EntityDef.LoadTagFromDBF_SetTags`
在纯引用情形（r=1 且 pk=0）不调用 SetTag，与伪代码"set_tag(0)"写法经 GetTag 读出
**等价**——两者无语义差异，区别只在内部字典是否有该键，任何读取方都观察不到。

### 运行时语义：热修通道

tag 值是服务端可下发的活数据，可不停机热修；写死在文本里的数值则改不动。
（观察渠道：游戏内热修——游戏未更新 dbf 文件而数值已变，此类更新往往局限于数值调整，
典型如加减费用。）官方的配合手法：
文本模板用占位符（如"造成${0}点伤害"）+ 一个 tag 存该数值——渲染时 builder 从 tag 取数
填占位，调数值只动 tag 不动文本（活库实例，36.x zhCN："造成${0}点伤害。你每恢复20点
生命值，伤害+3"）。费用/攻击力/生命值等数值属性因此全部走 tag，CARD asset 字段里没有它们。

### 使用方式

每张卡牌的标签以 `{m_tagId: m_tagValue}` 的形式聚合：

```python
for card_tag in CARD_TAG:
    cards[card_tag["m_cardId"]].setdefault('TAG', {})[card_tag["m_tagId"]] = card_tag["m_tagValue"]
```

