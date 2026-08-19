# TAG_LAST_KNOWN_COST_IN_HAND (466)

## 机制

卡牌在手牌时的最后已知费用——存储卡牌费用被临时修改前在手牌中的原始费用值。当费用被效果（减费、增费）修改后，此 tag 保留修改前的费用，用于历史记录中显示"实际打出时花费的费用"。

### 使用场景：历史记录

当卡牌被打出（CARD_PLAYED 或 WEAPON_PLAYED），`HistoryInfo` 创建历史记录副本实体时，将 COST tag 设置为 TAG_LAST_KNOWN_COST_IN_HAND 的值：

```csharp
this.m_duplicatedEntity.SetTag(GAME_TAG.COST, 
    this.m_originalEntity.GetTag(GAME_TAG.TAG_LAST_KNOWN_COST_IN_HAND));
```

这确保历史 tile 中显示的是卡牌实际被消耗的费用数值（如减费后的费用），而非 EntityDef 中的基础费用。

### 值的来源

运行时由费用修改效果同步更新——每当 COST 被修改时，服务端同步设置 TAG_LAST_KNOWN_COST_IN_HAND 记录修改后的值。CARD_TAG 中无记录（0 条）。

### 生命周期

- 手牌中：费用被修改时同步更新
- 卡牌被打出：HistoryInfo 读取此值设置历史记录中的 COST
- 卡牌离手：值失去意义

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
TAG_LAST_KNOWN_COST_IN_HAND = 466,
```

### HistoryInfo.cs — 历史记录使用最后已知费用
```csharp
if (this.m_infoType == HistoryInfoType.CARD_PLAYED 
    || this.m_infoType == HistoryInfoType.WEAPON_PLAYED)
{
    this.m_duplicatedEntity.SetTag(GAME_TAG.COST, 
        this.m_originalEntity.GetTag(GAME_TAG.TAG_LAST_KNOWN_COST_IN_HAND));
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COST | 48 | 费用——TAG_LAST_KNOWN_COST_IN_HAND 是 COST 的"先前值"记录 |
| HISTORY_PROXY | 54 | 历史代理——与历史记录创建逻辑相关 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0-10 | 修改后/原始的费用值 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | SET 端代码——哪个方法负责同步更新此 tag | 客户端仅查到 HistoryInfo 消费端 | 可能由服务端在 COST 变更时自动同步 |
