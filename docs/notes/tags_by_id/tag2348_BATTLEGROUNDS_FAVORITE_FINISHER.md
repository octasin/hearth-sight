# BATTLEGROUNDS_FAVORITE_FINISHER (2348)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BATTLEGROUNDS_FAVORITE_FINISHER 存储玩家在酒馆战棋中选择的"终结特效"（Finisher）ID。终结特效是玩家英雄攻击时播放的视觉特效动画（推测：在击败对手时触发，具体触发条件由服务端判定）。从名称推断，玩家可在战棋外观界面中选择 Finisher。

客户端读取此 tag 的值来确定使用哪个终结特效：
1. **获取特效配置**：`FinisherGameplaySettings.GetFinisherGameplaySettings()` 读取 tag 值作为 Finisher ID，从 `BattlegroundsFinisher` dbf 表中查找对应的特效资源配置。
2. **播放特效**：`AttackSpellController` 在英雄攻击时读取此 tag，加载并播放对应的特效动画。

客户端也写入此 tag：`Cheats.cs` 中允许调试命令直接设置 Finisher ID（用于开发测试）。推测正常游戏中此 tag 的值由服务端根据玩家外观配置写入——客户端代码中未发现正常写入路径，客户端主要是读取侧。

### 值的来源

值由服务端根据玩家的战棋外观收藏设置写入。客户端在 `FinisherGameplaySettings.GetFinisherGameplaySettings()` 中通过 `GetTag(GAME_TAG.BATTLEGROUNDS_FAVORITE_FINISHER)` 读取，若值为 0 或无效则 fallback 到默认 Finisher（ID=1）。

### 生命周期

对局开始时由服务端设置为玩家选择的 Finisher ID，对局中不变。`Cheats.cs` 中的 `SetTag` 写入仅存在于调试路径，非正常游戏流程。

## 代码引用

### FinisherGameplaySettings.cs — `GetFinisherGameplaySettings()`（行：12）

```csharp
public static FinisherGameplaySettings GetFinisherGameplaySettings(Entity hero)
{
    int num = hero.GetTag(GAME_TAG.BATTLEGROUNDS_FAVORITE_FINISHER);
    if (num <= 0)
    {
        Log.Spells.PrintError(hero.GetDebugName()
            + " has no tag BATTLEGROUNDS_FAVORITE_FINISHER. Using Default Finisher.",
            Array.Empty<object>());
        num = 1;
    }
    BattlegroundsFinisherDbfRecord record = GameDbf.BattlegroundsFinisher.GetRecord(num);
    if (record == null)
    {
        Log.Spells.PrintError(string.Format(
            "No Finisher was found for Finisher ID {0}. Using default finisher.", num),
            Array.Empty<object>());
        record = GameDbf.BattlegroundsFinisher.GetRecord(1);
    }
    AssetReference assetReference = AssetReference.CreateFromAssetString(record.GameplaySettings);
    AssetHandle<FinisherGameplaySettings> assetHandle = (assetReference != null)
        ? AssetLoader.Get().LoadAsset<FinisherGameplaySettings>(assetReference,
            AssetLoadingOptions.None) : null;
```

读取英雄实体的 `BATTLEGROUNDS_FAVORITE_FINISHER` tag 值作为 Finisher ID，通过 `BattlegroundsFinisher` dbf 表查找对应的 `FinisherGameplaySettings` 资源。如果 tag 值无效或记录不存在，回退到默认 Finisher（ID=1）。

### AttackSpellController.cs — 攻击特效加载（行：74）

```csharp
FinisherGameplaySettings finisherGameplaySettings =
    FinisherGameplaySettings.GetFinisherGameplaySettings(entity);
Card target = base.GetTarget();
Entity entity2 = target.GetEntity();
bool flag = entity.IsControlledByOpposingSidePlayer();
string text = this.GetSpellPath(entity, entity2, flag, finisherGameplaySettings);
if (string.IsNullOrEmpty(text))
{
    AssetReference assetReference = AssetReference.CreateFromAssetString(
        GameDbf.BattlegroundsFinisher.GetRecord(1).GameplaySettings);
    finisherGameplaySettings = AssetLoader.Get().LoadAsset<FinisherGameplaySettings>(
        assetReference, AssetLoadingOptions.None).Asset;
    int tag = entity.GetTag(GAME_TAG.BATTLEGROUNDS_FAVORITE_FINISHER);
    if (flag)
    {
        Log.Spells.PrintError(string.Format(
            "Finisher ID {0} is missing a small opponent finisher prefab entry...", tag),
            Array.Empty<object>());
        text = finisherGameplaySettings.SmallOpponentPrefab;
    }
    else
    {
        Log.Spells.PrintError(string.Format(
            "Finisher ID {0} is missing a small finisher prefab entry...", tag),
            Array.Empty<object>());
        text = finisherGameplaySettings.SmallPrefab;
    }
```

攻击特效控制器在播放 Finisher 特效时，先通过 `GetFinisherGameplaySettings` 获取配置，若特效路径为空则读取 tag 值用于错误日志（记录是哪个 Finisher ID 缺少配置），并回退到默认特效。

### AttackSpellController.cs — 特效实例化失败处理（行：118）

```csharp
int tag2 = entity.GetTag(GAME_TAG.BATTLEGROUNDS_FAVORITE_FINISHER);
Log.Spells.PrintError(string.Format(
    "Finisher ID {0} failed to instantiate finisher spell at {1}. No spell will be played.",
    tag2, text), Array.Empty<object>());
```

当 Finisher 特效实例化失败时，读取 tag 值用于错误日志，记录是哪个 Finisher ID 的特效加载失败。

### Cheats.cs — 调试命令（行：7138）

```csharp
actor3.GetEntity().SetTag(GAME_TAG.BATTLEGROUNDS_FAVORITE_FINISHER, num);
int tagValue = flag ? 999 : 1;
actor3.GetEntity().SetTag(GAME_TAG.ATK, tagValue);
actor4.GetEntity().SetTag(GAME_TAG.DAMAGE, tagValue);
```

调试/作弊命令中直接设置英雄实体的 `BATTLEGROUNDS_FAVORITE_FINISHER` tag。这不是正常游戏流程——仅在开发调试时使用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ATK | 38 | Cheats 中与 Finisher 同一代码块内调试设置 |
| DAMAGE | 39 | Cheats 中与 Finisher 同一代码块内调试设置 |

## 值语义

**类型**：数值（引用 Finisher ID）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 未设置 Finisher，fallback 到默认（ID=1） |
| 1 | 默认 Finisher |
| >1 | 对应的 BattlegroundsFinisher dbf 记录 ID |

## dbf

dbf 无直接记录。此 tag 的值引用 `BattlegroundsFinisher` dbf 表的 ID——tag 值是间接引用，不是 dbf 中的 `m_tagId` 字段。客户端通过 `GameDbf.BattlegroundsFinisher.GetRecord(num)` 按 tag 值查找对应记录。
