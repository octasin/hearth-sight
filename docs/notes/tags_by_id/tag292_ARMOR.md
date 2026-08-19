# ARMOR (292)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 7 files, 9 call sites
> `_query_dbf_tag.py` → 208 records (CARD_TAG 204 + CARD_CHANGE 3 + SUBSET_RULE 1) | `_query_card_tag.py` → 204 cards

## 机制

ARMOR 是挂在英雄实体上的数值 tag，表示英雄当前的护甲值。护甲是独立的生命缓冲——从游戏机制推断，英雄受到伤害时优先扣除护甲，护甲耗尽后才扣减生命值。此扣除优先级客户端代码未直接展示——由服务端结算。

客户端通过 `GetArmor()` 读取护甲值（EntityBase.cs），通过 `OnRealTimeTagChanged` 监听实时变化（Entity.cs）。写入方包含两类：服务端通过结算系统写入护甲值变化；客户端在特定场景通过 `SetTag(GAME_TAG.ARMOR, ...)` 写入——如队友观战的发现选择界面（护甲设为 0 以隐藏护甲显示）、队友英雄选择界面（从 entityDef 读取护甲值写入实体）。

面板渲染由 `Actor.UpdateArmorTextMesh` 负责——读取 entityDef 的 ARMOR 值显示在护甲 UI 元素上，值为 0 或实体有隐藏属性时隐藏护甲对象。

### 值的来源

主要来源是服务端写入（对局中随伤害结算递减）。酒馆战棋中英雄初始护甲值在 dbf 静态配置（204 张战棋英雄卡牌）。客户端侧，TeammateHeroSelectViewer 和 TeammateDiscoverViewer 有 SetTag 写入——均用于队友 UI 的数据同步场景，非核心游戏逻辑的写入路径。

### 生命周期

初始值由 dbf 配置或为 0。受到伤害时护甲优先扣除。推测治疗通常不恢复护甲（仅恢复生命）——客户端代码未展示治疗对护甲的影响。符文/法术等特殊效果可直接修改护甲值。对局中护甲值随结算动态变化——客户端通过 `OnRealTimeTagChanged` 实时跟踪。

## 代码引用

### EntityBase.cs — `GetArmor()`（行：816-819）
```csharp
public int GetArmor()
{
    return this.GetTag(GAME_TAG.ARMOR);
}
```
EntityBase 上的护甲读取方法——与 `GetHealth()`（行 810-812）并列，共同构成英雄生存状态的两项核心读取接口。

### Entity.cs — `OnRealTimeTagChanged()`（行：214-217）
```csharp
if (tag == GAME_TAG.ARMOR)
{
    this.SetRealTimeArmor(change.Value);
    return;
}
```
实时 tag 变更监听：ARMOR 变化时调用 `SetRealTimeArmor(change.Value)` 更新客户端缓存。与 PARENT_CARD、POISONOUS 等并列处理。

### Entity.cs — 批量 tag 加载（行：2894-2896）
```csharp
if (name == GAME_TAG.ARMOR)
{
    this.SetRealTimeArmor(tag.Value);
    continue;
}
```
实体初始化时从网络批量加载 tag，ARMOR 被单独处理（调用 `SetRealTimeArmor` 而非通用 `SetTag`），确保实时护甲缓存与 tag 值同步。

### Actor.cs — `UpdateArmorTextMesh()`（行：3005-3025）
```csharp
private void UpdateArmorTextMesh(EntityDef entityDef)
{
    if (this.m_armorTextMesh == null)
    {
        return;
    }
    int tag = entityDef.GetTag(GAME_TAG.ARMOR);
    if (tag == 0 || this.HasHideStats(entityDef))
    {
        if (this.m_armorObject != null && this.m_armorObject.activeSelf)
        {
            this.m_armorObject.SetActive(false);
        }
        this.m_armorTextMesh.Text = "";
        return;
    }
    if (this.m_armorObject != null && !this.m_armorObject.activeSelf)
    {
        this.m_armorObject.SetActive(true);
    }
    this.m_armorTextMesh.Text = Convert.ToString(tag);
}
```
Actor 渲染层读取护甲值：若值为 0 或实体隐藏属性，则隐藏护甲 UI 对象并清空文本；护甲 > 0 时激活护甲对象并显示护甲数值。

### Card.cs — tag 变更处理（行：2808-2812）
```csharp
if (tag != GAME_TAG.ARMOR && tag != GAME_TAG.HEALTH_DISPLAY)
{
    goto IL_72;
}
goto IL_6E;
```
Card 的 OnTagChanged 分支中，ARMOR 和 HEALTH_DISPLAY 被归为需要更新卡牌显示的关键 tag——两者变化时跳过提前退出的 goto，继续执行后续的视觉效果刷新逻辑。

### TeammateViewer.cs — 队友伤害溅射计算（行：275-283）
```csharp
int tag = tagMap.GetTag(GAME_TAG.DAMAGE);
int tag2 = newTagMap.GetTag(GAME_TAG.DAMAGE);
int tag3 = tagMap.GetTag(GAME_TAG.ARMOR);
int tag4 = newTagMap.GetTag(GAME_TAG.ARMOR);
int num = tag2 - tag + (tag3 - tag4);
if (num > 0)
{
    this.DoTeammateDamageSplat(entityActor, num);
}
```
队友观战模式中，分别读取旧 tagMap 和新 tagMap 的 DAMAGE 和 ARMOR 值，计算总变化量：`(新伤害 - 旧伤害) + (旧护甲 - 新护甲)`。这意味着护甲损失被视为"有效伤害"的一部分——护甲减少时同样触发伤害溅射数字显示。

### TeammateDiscoverViewer.cs — 发现选项护甲清零（行：154）
```csharp
entity.SetTag(GAME_TAG.ARMOR, 0);
```
在创建队友发现选项的 Actor 时，主动将 ARMOR 设为 0——防止发现选项卡牌上显示无关的护甲值。这是客户端侧 SetTag 写入，非游戏逻辑路径。

### TeammateHeroSelectViewer.cs — 队友英雄护甲同步（行：61）
```csharp
entity.SetTag(GAME_TAG.ARMOR, fullDef.EntityDef.GetArmor());
```
队友英雄选择界面中，从英雄完整定义的 EntityDef 读取护甲值（`GetArmor()`），写入到展示用的实体上——用于在队友选择阶段正确显示英雄护甲信息。这是客户端侧 SetTag 写入。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 204 | 酒馆战棋英雄初始护甲值——204 张英雄卡牌配置。值范围 0-20，最常见值为 5（58 张）、18（20 张）、14（19 张）、15（18 张）、12（17 张） |
| CARD_CHANGE | 3 | 卡牌改动记录（平衡调整） |
| SUBSET_RULE | 1 | 子集规则引用（按护甲范围筛选卡牌） |
| isReferenceTag | 4 | 4 条 CARD_TAG 记录为引用 tag（isReferenceTag=1） |

## 值语义

**类型**：整数（≥ 0）。0 = 无护甲（标准模式英雄默认值）；正值 = 护甲点数。酒馆战棋中随英雄种类不同，初始值在 0-20 范围内。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALTH | 45 | 与 ARMOR 并列——两者共同构成英雄生存状态。GetHealth() 和 GetArmor() 在 EntityBase 中相邻定义 |
| DAMAGE | 44 | 同属 TeammateViewer 的伤害溅射计算——ARMOR 减少量与 DAMAGE 增加量联合计算总有效伤害 |
| HEALTH_DISPLAY | 361 | 同属 Card.cs 的 OnTagChanged 关键 tag 组——两者值变化时均触发卡牌显示刷新 |
| PARENT_CARD | 316 | 同属 OnRealTimeTagChanged 中 ARMOR 的相邻处理分支 |
