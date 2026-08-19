# KEEP_HERO_CLASS (3382)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 5 records (CARD_TAG.json) | `_query_card_tag.py` -> 5 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记替换英雄时保留原英雄职业的卡牌。当一张卡牌打出后替换当前英雄（如英雄牌），如果新英雄带有此 tag，则新英雄会继承原英雄的 CLASS 和 MULTIPLE_CLASSES。

客户端唯一消费点在 `Player.SetHero()`：当设置新英雄时，如果旧英雄存在且新英雄带有 KEEP_HERO_CLASS，则从旧英雄复制 CLASS 和 MULTIPLE_CLASSES 到新英雄。这意味着新英雄不会改变玩家的职业身份——法术学校、阵营限制等保持与旧英雄一致。

写入方（SetTag）推测由服务端或 power 脚本在英雄实体创建时设置，客户端仅读取。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——5 张卡牌带有此 tag，值均为 1（布尔）。推测这些卡牌均为英雄牌，打出后替换英雄但保留职业。

### 生命周期

卡牌在 dbf 中静态配置。对局中在 `SetHero()` 调用时读取一次（英雄替换瞬间），不会反复读取。

## 代码引用

### Player.cs — `SetHero()`（行：449-456）

```csharp
public virtual void SetHero(Entity hero)
{
    if (this.m_hero != null && hero != null && hero.HasTag(GAME_TAG.KEEP_HERO_CLASS))
    {
        hero.SetTag(GAME_TAG.CLASS, this.m_hero.GetTag(GAME_TAG.CLASS));
        hero.SetTag(GAME_TAG.MULTIPLE_CLASSES, this.m_hero.GetTag(GAME_TAG.MULTIPLE_CLASSES));
    }
    this.m_hero = hero;
    Action<Entity> onPlayerHeroUpdated = this.m_onPlayerHeroUpdated;
    if (onPlayerHeroUpdated != null)
    {
        onPlayerHeroUpdated(this.m_hero);
    }
```

在设置新 hero 之前，检查旧 hero 和新 hero 是否都不为 null，以及新 hero 是否带 KEEP_HERO_CLASS。满足条件时，将旧 hero 的 CLASS 和 MULTIPLE_CLASSES 复制到新 hero。这确保英雄替换后职业身份不变。

### GAME_TAG.cs — 枚举定义（行：1113）

```csharp
KEEP_HERO_CLASS = 3382,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CLASS | 199 | 从旧英雄复制的目标 tag——职业枚举值。GAME_TAG.cs 行 1111 |
| MULTIPLE_CLASSES | 476 | 从旧英雄复制的目标 tag——多职业标记。GAME_TAG.cs 行 1303（隐式赋值） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 英雄替换时正常改变职业 |
| 1 | 英雄替换时保留原英雄职业（复制 CLASS 和 MULTIPLE_CLASSES） |

### dbf 记录

5 张卡牌在 CARD_TAG 中配置此 tag，值均为 1，均为英雄牌（从名称和机制推断）。
