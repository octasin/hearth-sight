# PLAYER_DEATHRATTLE (4398)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 1 files, 1 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 存储一个实体 ID，指向与英雄的"玩家亡语"效果关联的法术卡牌实体。当英雄带有亡语类效果时，此 tag 的值指向一个由服务端创建的法术实体——该法术实体承载亡语的具体逻辑（类似 `GHOSTLY` 或 `SECRET` 的关联机制）。

客户端在 `PlayerDeathrattle.GetDeathrattleEntity()` 中读取此 tag 的值，将其作为实体 ID 在 GameState 中查找对应的法术实体。若值非 0 但找不到对应实体，会打印错误日志。

### 值的来源

运行时由服务端设置——当英雄获得亡语效果时，服务端创建对应的法术实体并将其 ID 写入此 tag。

### 生命周期

英雄获得亡语效果时由服务端写入（值 = 法术实体 ID）。亡语触发或英雄死亡后，服务端可能清除或重置。

## 代码引用

### PlayerDeathrattle.cs — `GetDeathrattleEntity()`（行 111）

```csharp
private void GetDeathrattleEntity(Actor actor)
{
    this.m_heroEntity = actor.GetEntity();
    int tag = this.m_heroEntity.GetTag(GAME_TAG.PLAYER_DEATHRATTLE);
    GameState gameState = GameState.Get();
    Entity entity = (gameState != null) ? gameState.GetEntity(tag) : null;
    if (entity == null && tag != 0)
    {
        Log.Gameplay.PrintError("{0}.GetDeathrattleEntity(): Unable to find linked Deathrattle Spell Card with Id {1}", new object[]
        {
            this,
            tag
        });
    }
```

读取英雄实体上的 `PLAYER_DEATHRATTLE` 值（作为实体 ID），然后在 GameState 中查找对应的法术实体。若找不到且 tag 值为非 0，输出错误日志——这是个异常状态，说明法术实体已被移除但 tag 未清理。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| GHOSTLY | 785 | 类似的实体关联模式——存储指向暗影法术实体的 ID |
| SECRET | 219 | 类似的实体关联模式——存储指向奥秘实体的 ID |

## 值语义

**类型**：数值（实体 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无亡语效果 |
| N | 指向亡语法术实体的实体 ID |
