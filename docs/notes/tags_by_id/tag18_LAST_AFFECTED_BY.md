# LAST_AFFECTED_BY (18)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> depth: standard

## 机制

存储最后一个"影响"了此实体的实体 ID。所谓"影响"由服务端定义，典型场景包括：造成伤害的来源、发动攻击的随从、触发变形/召唤的效果来源。

客户端本身不写入此 tag —— 它是随服务端 power history 下发的 `tagChange` 事件同步到客户端的。客户端代码只读取它来回答"谁对他做了这件事"这一归属问题。

### 值的来源

服务端在 power 结算过程中写入。客户端通过 `Network.HistTagChange` 接收 tag 18 的变更，并在本地实体上调用 `SetTag(18, value)` 同步。

**不在 dbf 中**：`CARD_TAG.json` 中没有 `"m_tagId": 18` 的静态赋值记录。此 tag 纯属运行时字段。

### 生命周期

- **写入**：服务端 power 脚本执行过程中，对受到影响的实体设置 `LAST_AFFECTED_BY = sourceEntityId`
- **读取**：客户端在多个时机消费此值，均在单个 power task list 处理期间
- **覆盖**：同一实体在后续被另一个实体影响时会覆盖旧值
- **持久性**：tag value 随 entity 存在，实体离开 PLAY 后不再有意义

## 代码引用

### DeathSpellController.cs — `PickDeathSoundCardIndex()` / `WasAttackedBy()`（行：61-102）

```csharp
private int PickDeathSoundCardIndex()
{
    if (this.m_targets.Count == 2)
    {
        Card card = this.m_targets[0];
        Card card2 = this.m_targets[1];
        Entity entity = card.GetEntity();
        Entity entity2 = card2.GetEntity();
        if (this.WasAttackedBy(entity, entity2))
        {
            if (this.CanPlayDeathSound(entity))
            {
                return 0;
            }
            return 1;
        }
        else if (this.WasAttackedBy(entity2, entity))
        {
            if (this.CanPlayDeathSound(entity2))
            {
                return 1;
            }
            return 0;
        }
    }
    // ...
}

private bool WasAttackedBy(Entity defender, Entity attacker)
{
    return attacker.HasTag(GAME_TAG.ATTACKING)
        && defender.HasTag(GAME_TAG.DEFENDING)
        && defender.GetTag(GAME_TAG.LAST_AFFECTED_BY) == attacker.GetEntityId();
}
```

当两个随从互撞双亡时，通过比较 `defender.LAST_AFFECTED_BY` 与 `attacker.GetEntityId()` 来判断攻击者是谁，从而决定播放哪个随从的死亡音效。

### GameUtils.cs — `GetEntitiesKilledBySourceAmongstTargets()`（行：1456-1503）

```csharp
public static List<global::Entity> GetEntitiesKilledBySourceAmongstTargets(
    int damageSourceID, List<global::Entity> targetEntities)
{
    // 克隆目标实体列表用于模拟 tag 变更
    List<global::Entity> list = new List<global::Entity>();
    foreach (global::Entity entity in targetEntities)
    {
        if (entity != null)
            list.Add(entity.CloneForZoneMgr());
    }
    List<global::Entity> list2 = new List<global::Entity>();

    // 遍历 power queue 中的 tag 变更
    for (int i = 0; i < list3.Count; i++)
    {
        List<PowerTask> taskList = list3[i].GetTaskList();
        for (int j = 0; j < taskList.Count; j++)
        {
            PowerTask powerTask = taskList[j];
            Network.HistTagChange tagChange = powerTask.GetPower() as Network.HistTagChange;
            if (tagChange != null)
            {
                // 先同步 LAST_AFFECTED_BY 到克隆实体
                if (tagChange.Tag == 18)
                {
                    global::Entity entity2 = list.Find(
                        (global::Entity targetEntity) =>
                            targetEntity.GetEntityId() == tagChange.Entity);
                    if (entity2 != null)
                    {
                        entity2.SetTag(18, tagChange.Value);
                    }
                }
                // 检查是否进入墓地（ZONE=49, GRAVEYARD=4）：判断击杀者
                else if (tagChange.Tag == 49 && tagChange.Value == 4)
                {
                    global::Entity entity3 = list.Find(
                        (global::Entity targetEntity) =>
                            targetEntity.GetEntityId() == tagChange.Entity);
                    if (entity3 != null
                        && entity3.GetTag(GAME_TAG.LAST_AFFECTED_BY) == damageSourceID)
                    {
                        list2.Add(entity3);
                    }
                }
            }
        }
    }
    return list2;
}
```

此方法用于判断"哪些目标实体是被指定伤害源击杀的"。它在克隆实体上重放 power history 中 tag 18（`LAST_AFFECTED_BY`）的变更，然后在实体进入墓地（tag 49 值 4）时检查 `LAST_AFFECTED_BY` 是否等于 `damageSourceID`，从而归属击杀。

### ZoneMgr.cs — `FindLocalChangeListMatchingServerChangeList()`（行：1778-1820）

```csharp
private ZoneChangeList FindLocalChangeListMatchingServerChangeList(
    ZoneChangeList serverChangeList)
{
    foreach (ZoneChangeList zoneChangeList in this.m_localChangeListHistory)
    {
        int predictedPosition = zoneChangeList.GetPredictedPosition();
        foreach (ZoneChange zoneChange in zoneChangeList.GetChanges())
        {
            global::Entity entity = zoneChange.GetEntity();
            TAG_ZONE destinationZoneTag = zoneChange.GetDestinationZoneTag();
            TAG_ZONE sourceZoneTag = zoneChange.GetSourceZoneTag();
            if (destinationZoneTag != TAG_ZONE.INVALID)
            {
                bool flag = sourceZoneTag != destinationZoneTag;
                List<ZoneChange> changes = serverChangeList.GetChanges();
                for (int i = 0; i < changes.Count; i++)
                {
                    ZoneChange zoneChange2 = changes[i];
                    global::Entity entity2 = zoneChange2.GetEntity();
                    if (entity == entity2)
                    {
                        if (flag)
                        {
                            // ...
                            if (destinationZoneTag == TAG_ZONE.PLAY
                                && entity.HasTag(GAME_TAG.TRANSFORMED_FROM_CARD)
                                && entity.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD)
                                    != entity.GetTag(GAME_TAG.DATABASE_ID))
                            {
                                int tag = entity.GetTag(GAME_TAG.LAST_AFFECTED_BY);
                                global::Entity entity3 = GameState.Get().GetEntity(tag);
                                if (entity3 != null
                                    && GameUtils.TranslateCardIdToDbId(
                                        entity3.GetCardId(), false) == 61187)
                                {
                                    goto IL_12E;
                                }
                            }
                        }
                        // 位置匹配逻辑
                    }
                }
            }
        }
    }
}
```

客户端在同步本地预测与服务器实际的 zone change 时，对于被变形进入 PLAY 的实体，通过 `LAST_AFFECTED_BY` 查找造成变形的源实体。如果是 Oh My Yogg!（DBID 61187），则跳过该实体的位置匹配（因为 Oh My Yogg! 可能改变了卡的归属和目标，导致位置预测不可靠）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| `ZONE` | 49 | `GetEntitiesKilledBySourceAmongstTargets` 中与 `LAST_AFFECTED_BY` 组合判断击杀归属 |
| `ATTACKING` | 38 | `WasAttackedBy` 中与 `LAST_AFFECTED_BY` 组合判断攻击关系 |
| `DEFENDING` | 36 | 同上 |
| `TRANSFORMED_FROM_CARD` | 435 | `FindLocalChangeListMatchingServerChangeList` 中与 `LAST_AFFECTED_BY` 组合处理变形来源 |
| `NUM_TURNS_LAST_AFFECTED_BY` | 3464 | 类似语义但作用于玩家实体，存储给予额外回合的实体 ID |

## 值语义

**类型**：引用（实体 ID，即 `entity.GetEntityId()` 的返回值）

| 值 | 含义 |
|----|------|
| 正整数 | 最后影响此实体的 entity ID |
| 0 | 未被任何实体影响 / 初始状态 |

该值本身不携带类型信息 —— 消费者需要结合其他 tag（`ATTACKING`/`DEFENDING`、`ZONE` 变更、`TRANSFORMED_FROM_CARD`）来判断"影响"的具体性质。
