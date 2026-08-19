# FRENZY (1637)

## 机制

狂乱关键字 tag——标记随从拥有"狂乱"效果：在本回合中第一次受伤并存活后触发。是炉石的可收集卡牌关键字之一。

### 客户端消费端

客户端在 EntityBase 中提供 `HasFrenzy()` 方法进行 HasTag 检查，用于两个场景：

1. **关键字 SpellType 判定**：`EntityBase.GetSpellTypeForKeyword()` 中，如果 `HasFrenzy()` 返回 true，返回 `SpellType.FRENZY`，决定触发狂乱效果时播放的视觉特效类型
2. **卡牌文本渲染**：通过 HasTag 判断是否需要在卡牌文本上展示"狂乱"关键字加粗样式

### 值的来源

dbf 静态数据。CARD_TAG 中有 32 条记录，distinct value 仅 1（布尔语义），其中部分记录设置了 `isReferenceTag=1`（表示此 tag 是通过引用 tag 机制从关联卡牌继承的）。

### 生命周期

- 对局开始：从 dbf 初始化（卡牌定义的狂乱属性）
- 对局中：卡牌首次受伤并存活后，服务端触发狂乱效果；tag 本身不变（只是标记）
- 客户端：HasFrenzy() 查询 + SpellType 判定

## 代码引用

### GAME_TAG.cs — enum 定义（行 1615）
```csharp
// Token: 0x04010CB9 RID: 68793
FRENZY = 1637,
```

### EntityBase.cs — `HasFrenzy()`（行 250）
```csharp
public bool HasFrenzy()
{
    return this.HasTag(GAME_TAG.FRENZY);
}
```
HasTag 包装方法——被其他系统调用判断实体是否有狂乱关键字。

### EntityBase.cs — `GetSpellTypeForKeyword()` 中的 FRENZY 判定（行 1394-1397）
```csharp
if (this.HasFrenzy())
{
    return SpellType.FRENZY;
}
```
关键字特效类型判定——狂乱实体返回 `SpellType.FRENZY`，用于确定触发狂乱效果时播放的视觉特效。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLBURST | 2261 | 类似的关键字（受伤后触发 vs 施法后触发） |
| HONORABLE_KILL | 2352 | 类似的关键字（消灭随从后触发 vs 受伤后触发） |
| AVENGE | 2260 | 类似的关键字（友方随从死亡后触发 vs 受伤后触发） |

（以上均为 EntityBase.GetSpellTypeForKeyword() 的同一 switch 链中的关键字 tag。）

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 不存在 | 无狂乱效果 |
| 1 | 有狂乱效果（受伤并存活后触发） |

dbf 中 32 条记录，全部值为 1。部分记录 `isReferenceTag=1`。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 狂乱效果的具体触发逻辑（受伤/存活判定）在服务端 | 客户端仅做 HasTag 查询和特效类型判定，未找到触发逻辑代码 | 关键字效果触发由服务端 power 脚本管理 |
| 2 | isReferenceTag 的具体引用目标——通过哪个引用 tag 从哪个父卡牌继承 | 客户端代码中未展示引用解析逻辑 | dbf 中有多条 isReferenceTag=1 的记录 |
