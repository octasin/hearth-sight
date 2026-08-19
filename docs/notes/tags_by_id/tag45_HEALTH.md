# HEALTH (45)

## 机制

实体的生命值（血量）——随从和英雄的核心属性。当生命值降为 0 或以下时，随从被摧毁，英雄输掉对局。

**实际显示生命 = HEALTH - DAMAGE**。HEALTH 存储当前生命值（含 buff/debuff），DAMAGE (44) 存储已受伤害。UI 展示的是差值。

HEALTH 可被多种效果修改：
- **buff**：增加生命值（如 +2 生命）→ HEALTH 增加
- **debuff**：减少生命值（如 -2 生命）→ HEALTH 减少
- **伤害**：不修改 HEALTH，而是增加 DAMAGE
- **治疗**：减少 DAMAGE（不修改 HEALTH）
- **设为固定值**：直接修改 HEALTH（如"变为 1 点生命"）

### 客户端消费端

HEALTH 是客户端读取最频繁的 tag 之一，涉及 UI 渲染、收藏统计、AI 调试、回放等多个系统：

- **Actor.cs**：渲染生命值文本（UpdateHealthTextMesh、UpdateMinionHealthText、UpdateHealthText）
- **CollectionUtils/CollectionDeck**：收藏卡牌数据模型中的生命值字段
- **Entity/EntityBase**：GetHealth()、SetRealTimeHealth()、隐藏实体重置
- **Card.cs / Hearthstone/UI/Card.cs**：卡牌 UI 展示生命值
- **TeammateViewer.cs**：队友观察模式展示
- **AdventureBookPageDisplay / AdventureDungeonCrawlDisplay**：冒险模式显示
- **RewindGameSpellController**：回放功能
- **GameDbfIndex**：dbf 索引中的生命值字段

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 15058 条记录——是所有 tag 中记录数最多的，因为每张有生命值的卡牌/英雄/随从都有定义。distinct values 覆盖 0 到 15000 的广泛范围。

### 生命周期

- 对局开始：从 dbf 中的 HEALTH 值初始化
- 对局中：通过 buff/debuff/aura/伤害/治疗修改
- 隐藏实体时：重置为 EntityDef 原始健康值
- 客户端实时更新：通过 SetRealTimeHealth() 反映变化

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
// Token: 0x0401099D RID: 67997
HEALTH = 45,
```

### EntityBase.cs — `GetHealth()`（行 812）
```csharp
public int GetHealth() { return this.GetTag(GAME_TAG.HEALTH); }
```
基础读取——绝大部分调用链的入口。

### Entity.cs — 实时 tag 变更处理（行 2844）
```csharp
case GAME_TAG.HEALTH:
    this.SetRealTimeHealth(change.Value);
    return;
```
HEALTH 变化时立即通知 UI 端更新。

### Entity.cs — 隐藏实体时重置（行 64）
```csharp
base.SetTag(GAME_TAG.HEALTH, entityDef.GetHealth());
```
实体回到隐藏区时，重置为 EntityDef 的原始生命值（清除对局中的 buff/debuff）。

### Actor.cs — 渲染生命值文本（行 2999-3708+）
```csharp
// UpdateHealthTextMesh(EntityDef)
if (entityDef.HasTag(GAME_TAG.HIDE_HEALTH_NUMBER)) { /* ... */ }
int health = entityDef.GetHealth(); // GetHealth() 内部读 HEALTH tag

// UpdateHealthTextMesh(Entity)  
int num = entity.GetHealth();
int defHealth = entity.GetDefHealth();
int num2 = entity.GetDamage();
int num3 = num - num2; // 当前显示生命 = HEALTH - DAMAGE
if (entity.IsDormant()) {
    if (entity.HasCachedTagForDormant(GAME_TAG.HEALTH))
        num = entity.GetCachedTagForDormant(GAME_TAG.HEALTH);
}
```
Actor 在多个渲染路径中读取 HEALTH 和 DAMAGE 来计算显示值。

### CollectionUtils.cs / CollectionDeck.cs — 收藏/套牌（行 552, 618 等）
```csharp
cardDataModel.Health = entityDef.GetTag(GAME_TAG.HEALTH);
```
收藏页面和套牌编辑中读取 HEALTH 展示卡牌属性。

### TeammateViewer.cs — 队友观察（行 333, 353）
```csharp
entityActor.UpdateMinionHealthText(entityDef.GetHealth(), entityData.Health, damage, ...);
```
队友观察模式中展示实体生命值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DAMAGE | 44 | 已受伤害——剩余生命 = HEALTH - DAMAGE |
| ATK | 47 | 攻击力——随从的另一核心属性 |
| ARMOR | 292 | 护甲——英雄的额外生命缓冲（在 HEALTH 之上） |
| HIDE_HEALTH | 682 | 隐藏生命值显示——Actor 渲染时检查 |
| ENABLE_HEALTH_DISPLAY | ? | Actor.cs 中与 HIDE_HEALTH 并列检查——控制是否启用健康值显示 |
| HEALTH_DISPLAY | ? | 替代性健康值显示——Actor 中使用此值替代实际 HEALTH 显示 |
| HEALTH_DISPLAY_NEGATIVE | ? | 健康值取负显示——Actor 中检查此 tag 将 HEALTH_DISPLAY 值取反 |
| HIDE_HEALTH_NUMBER | 3471 | 隐藏健康数字但保留健康条——Actor 渲染路径中与 HIDE_HEALTH 并列检查 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 或以下 | 实体死亡/被摧毁 |
| 1-30 | 常规随从生命值范围 |
| 30+ | 高生命值随从/英雄/BOSS |

dbf 中 15058 条记录，是整个 CARD_TAG 中记录数最多的 tag。2 条 isReferenceTag 记录。

## 未确认汇总

无。HEALTH 是客户端和 dbf 中完整可观察的核心属性。所有修改（伤害、治疗、buff/debuff）均通过 tag 变更增量反映到客户端。
