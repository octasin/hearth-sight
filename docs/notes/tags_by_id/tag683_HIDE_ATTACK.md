# HIDE_ATTACK (683)

## 机制

隐藏攻击力显示——UI 层标记，单独隐藏实体的攻击力数字。是 HIDE_STATS (402) 的更细粒度替代：HIDE_STATS 隐藏全部数值，HIDE_ATTACK 仅隐藏攻击力。

### Actor.cs 中的检查

`Actor.UpdateAttackText()` 和 `UpdateMinionStatsImmediately()` 在渲染攻击力时同时检查 HIDE_STATS 和 HIDE_ATTACK：

```csharp
// UpdateAttackText
if (this.HasHideStats(entityDef) || entityDef.HasTag(GAME_TAG.HIDE_ATTACK))
{
    this.m_attackTextMesh.Text = "";
    this.m_attackTextMesh.gameObject.SetActive(false);
}

// 更新数值文本时也检查
if (this.HasHideStats(entity) || entity.HasTag(GAME_TAG.HIDE_ATTACK))
{
    this.UpdateNumberText(this.m_attackTextMesh, "", true, true);
    return;
}
```

### 与 HIDE_STATS 的关系

HIDE_STATS 和 HIDE_ATTACK / HIDE_HEALTH 是独立 tag，可组合使用：
- 仅 HIDE_ATTACK=1：只隐藏攻击力，生命值正常显示
- 仅 HIDE_STATS=1：隐藏所有数值（包括攻击力）
- 两者都为 1：效果同 HIDE_STATS

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 6 条记录，全部 tagValue=1。

### 生命周期

- 对局开始：从 dbf 初始化
- 客户端：Actor.cs 渲染攻击力时检查

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
HIDE_ATTACK = 683,
```

### Actor.cs — UpdateAttackText 检查
```csharp
if (this.HasHideStats(entityDef) || entityDef.HasTag(GAME_TAG.HIDE_ATTACK))
{
    this.m_attackTextMesh.Text = "";
    this.m_attackTextMesh.gameObject.SetActive(false);
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_STATS | 402 | 隐藏全部数值——HIDE_ATTACK 是更细粒度的单独控制 |
| HIDE_HEALTH | 682 | 隐藏生命值——对称的单独控制 tag |
| ATK | 47 | 攻击力——HIDE_ATTACK 隐藏的就是此值的显示 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常显示攻击力 |
| 1 | 隐藏攻击力数字 |

dbf 中 6 条记录。

## 未确认汇总

无。Actor.cs 中完整覆盖了消费端检查逻辑。
