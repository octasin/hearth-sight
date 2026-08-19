# NUM_TURNS_IN_PLAY (271)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

NUM_TURNS_IN_PLAY 是挂在实体上的计数器 tag，记录该实体在 PLAY 区（战场）已存活的回合数。值从实体进入战场时从 0 开始，每经过一个回合 +1。客户端通过 `GetNumTurnsInPlay()` 辅助方法读取。

此 tag 支持需要知道"在场回合数"的游戏机制——例如"在场每回合获得 +1/+1"、"存活超过 3 回合后触发"等效果。写入方未在客户端代码中——值由服务端在回合切换时递增更新。

### 值的来源

服务端写入。实体进入 PLAY 区时初始化为 0，每个回合结束时服务端递增。

### 生命周期

随实体在战场上的存留时间单调递增。实体离开 PLAY 区（死亡、回手、移除）后，此 tag 不再有意义。

## 代码引用

### EntityBase.cs — `GetNumTurnsInPlay()`（行：690-693）

```csharp
public int GetNumTurnsInPlay()
{
    return this.GetTag(GAME_TAG.NUM_TURNS_IN_PLAY);
}
```

EntityBase 暴露的便捷读取方法——封装 GetTag 调用返回实体在场回合数。此法与 `GetNumAttacksThisTurn()`（行 696）并列为 EntityBase 上的计数读取方法族。

## dbf 数据

无 dbf 记录——NUM_TURNS_IN_PLAY 是纯运行时计数器，值由服务端在对局中动态维护。

## 值语义

**类型**：整数计数器（≥ 0）。0 = 刚进入战场，1 = 已存活 1 回合，以此类推。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NUM_ATTACKS_THIS_TURN | 272 | 同属 EntityBase 计数方法族——`GetNumAttacksThisTurn()` 与 `GetNumTurnsInPlay()` 并列于源码相邻行 |
