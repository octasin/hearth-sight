# SECRET_DEATHRATTLE (789)

## 机制

控制一个实体的亡语是否对对手隐藏。带有此 tag 的随从，其亡语内容不会在**对手端**的卡牌 UI 和战斗日志中公开显示——对手只能看到"亡语"标签但不知道具体效果。己方玩家应正常看到完整的亡语描述（未在客户端代码中确认，见未确认汇总）。

此 tag 是一个增强型关键字（_query_card_tag.py 返回 `isPowerKeywordTag_count: 1`），仿照 SECRET (219) 的隐藏模式，但作用于亡语而非奥秘——亡语触发条件满足时仍正常执行（客户端代码中仅找到 UI 展示层的隐藏逻辑，无 gameplay 层拦截），仅文本展示被隐藏。

CARD_TAG 中仅 1 条记录（cardId 83923），值为 1（布尔型）。

### 值的来源

来自 dbf 卡牌数据（静态定义）。

### 生命周期

在卡牌数据加载时读取（EntityDef），随实体初始化传递到游戏内 Entity。在 Assembly-CSharp 中未找到 SetTag 调用，推断对局期间不会变化。

## 代码引用

### EntityBase.cs — `HasSecretDeathrattle()`（行：586-589）

```csharp
public bool HasSecretDeathrattle()
{
    return this.HasTag(GAME_TAG.SECRET_DEATHRATTLE);
}
```

封装方法，供其他系统查询实体是否具有秘密亡语。

### HistoryManager.cs — `CreateSecretDeathrattleEntity()`（行：157-177）

```csharp
private global::Entity CreateSecretDeathrattleEntity(global::Entity entity)
{
    if (!entity.HasSecretDeathrattle())
    {
        return null;
    }
    string text = "GIL_222t";
    if (string.IsNullOrEmpty(text))
    {
        return null;
    }
    global::Entity entity2 = new global::Entity();
    EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
    entity2.InitCard();
    entity2.ReplaceTags(entityDef.GetTags());
    entity2.LoadCard(text, null, false);
    entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
    entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
    entity2.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, entity.GetPremiumType());
    entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET, entity.GetWatermarkCardSetOverride());
    return entity2;
}
```

战斗日志系统在构建历史记录 tile 时，对秘密亡语实体创建一个替代显示实体（`GIL_222t` token），用于在对手端历史记录中替代真实亡语实体，从而隐藏亡语的真实内容。替代实体继承了原实体的控制器、zone、premium 和水印卡牌集。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEATHRATTLE | 217 | 本 tag 修饰亡语行为——亡语正常触发但文本隐藏 |
| SECRET | 219 | 类似的设计模式——对对手隐藏信息（奥秘隐藏触发条件，秘密亡语隐藏效果描述） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无秘密亡语（默认） |
| 1 | 此实体的亡语内容对对手隐藏 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 秘密亡语在己方端是否可见 | 客户端代码仅展示隐藏逻辑（生成替代实体给对手看），未明确处理己方端显示——但 HistoryManager 的替代逻辑出现在战斗日志构建中，应从己方视角可见完整信息 | 预期己方端应正常显示——隐藏仅针对对手，但未在代码中直接验证 |
| 2 | 替代实体 `GIL_222t` 是否对所有秘密亡语卡牌通用，还是仅限特定卡牌 | 该字符串在反编译代码中是硬编码常量，但不确定原始 IL 中是否有字符串替换——不同卡牌可能有不同的替代实体 | 反编译产物中检查为固定值，但需要确认是否所有断言都以此为替代实体 |
| 3 | 使用此 tag 的具体卡牌名称 | cardId 83923 已知但未从 dbf CARD 表反查卡牌名称 | 可通过 dbf CARD 表按 cardId 查询 |
