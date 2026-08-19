# OFF_HAND_WEAPON_ENTITY (775)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — HasTag/GetTag 存在

## 机制

OFF_HAND_WEAPON_ENTITY 是一个实体引用 tag，其值指向副手武器（off-hand weapon）的 entity ID。它在 Player 和武器区域管理中共有 3 个消费点：

1. **武器获取**：`Player.GetOffHandWeapon()` 通过 `GetTag(OFF_HAND_WEAPON_ENTITY)` 获取副手武器实体 ID，再通过 GameState 解析为 Entity 对象返回。这是获取副手武器的唯一客户端入口。
2. **武器替换时的区域管理**：`ZoneMgr.CreateLocalChangesFromTrigger()` 在处理武器进入 ZoneWeapon 或 ZoneBattlegroundQuestReward 的区域变更时，检查触发实体是否拥有 OFF_HAND_WEAPON_ENTITY tag。若有，取副手武器而非主手武器送入墓地——即副手武器被替换时，旧的副手武器进入坟场。
3. **武器区域布局**：`ZoneWeapon.UpdateLayoutImpl()` 在遍历武器区域卡片时，用 `HasTag(OFF_HAND_WEAPON_ENTITY)` 区分副手武器和主手武器，分别进行不同的布局定位（副手武器对齐到英雄技能区域）。

写入方未在客户端代码中，推测 tag 值由服务端在装备副手武器时设置到 Player 实体上。

## 代码引用

### Player.cs — GetOffHandWeapon()（行：609-612）

```csharp
// Token: 0x06005849 RID: 22601 RVA: 0x000AE961 File Offset: 0x000ACB61
public Entity GetOffHandWeapon()
{
    return GameState.Get().GetEntity(base.GetTag(GAME_TAG.OFF_HAND_WEAPON_ENTITY));
}
```

`GetTag` 读取副手武器的 entity ID 并解析为 Entity 对象。

### ZoneMgr.cs — CreateLocalChangesFromTrigger()（行：1151-1168）

```csharp
if (destinationZone is ZoneWeapon || destinationZone is ZoneBattlegroundQuestReward)
{
    destinationZone.GetCards();
    global::Player controller = triggerEntity.GetController();
    global::Entity entity2 = controller.GetMainHandWeapon();
    if (triggerEntity.HasTag(GAME_TAG.OFF_HAND_WEAPON_ENTITY))
    {
        entity2 = controller.GetOffHandWeapon();
    }
    if (entity2 != null)
    {
        global::Entity entity3 = entity2;
        ZoneChange zoneChange2 = new ZoneChange();
        zoneChange2.SetParentList(changeList);
        zoneChange2.SetEntity(entity3);
        zoneChange2.SetDestinationZone(this.FindZoneOfType<ZoneGraveyard>(destinationZone.m_Side));
        zoneChange2.SetDestinationZoneTag(TAG_ZONE.GRAVEYARD);
```

当触发实体进入武器区域且有副手武器标记时，获取副手武器并将其送入墓地（替换逻辑）。

### ZoneWeapon.cs — UpdateLayoutImpl()（行：59-77）

```csharp
private IEnumerator UpdateLayoutImpl()
{
    Card equippedWeapon = null;
    Card card = null;
    foreach (Card card2 in this.m_cards)
    {
        if (!(card2 == null))
        {
            Entity entity = card2.GetEntity();
            if (entity != null && entity.HasTag(GAME_TAG.OFF_HAND_WEAPON_ENTITY))
            {
                card = card2;
            }
            else
            {
                equippedWeapon = card2;
            }
        }
    }
    ZoneHeroPower zoneHeroPower = ZoneMgr.Get().FindZonesOfType<ZoneHeroPower>(this.m_Side)[0];
    if (card != null)
    {
        card.gameObject.transform.position = zoneHeroPower.transform.position;
        card.gameObject.transform.localScale = Vector3.one;
    }
```

遍历武器区域中的卡片，用 HasTag 区分副手武器和主手武器：副手武器对齐到英雄技能区域位置，主手武器使用默认布局。

### GAME_TAG.cs — 枚举定义（行：729）
```csharp
OFF_HAND_WEAPON_ENTITY = 775,
```

## 值语义

- **类型**：整数（entity ID 引用）
- **含义**：指向副手武器实体的 ID。Player 实体持有此 tag，值为当前装备的副手武器 entity ID
- **生命周期**：客户端只读。写入由服务端控制——推测在装备/卸下副手武器时由服务端设置/清除。推测 0 或缺失表示无副手武器。副手武器被摧毁或替换后 tag 的清除时机未在客户端代码中暴露。

## dbf 数据

无 dbf 记录——纯运行时 tag，不在任何卡牌上静态配置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAIN_HAND_WEAPON_ENTITY | 334 | 对应的主手武器实体引用 tag。ZoneMgr 中先取主手武器，再根据 OFF_HAND_WEAPON_ENTITY 判断是否切换为副手 |
