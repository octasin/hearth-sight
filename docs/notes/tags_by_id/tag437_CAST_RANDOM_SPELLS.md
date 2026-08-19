# CAST_RANDOM_SPELLS (437)

## 机制

随机施放法术——替代普通攻击为随机施法。当实体带有此 tag 时，其战吼/攻击 block 的处理方式变更：PowerTaskList 中的 `ShouldPlayBlockSpells()` 检查此标记，若来源实体有 CAST_RANDOM_SPELLS 则跳过常规 spell 播放流程。

### 效果表现

有 CAST_RANDOM_SPELLS 的实体不进行指向性普通攻击，而是随机选择一个法术施放到随机目标。典型用例：
- 尤格萨隆效果——战吼随机施放多个法术
- 冒险模式 Boss 的特殊攻击模式（随机施法代替攻击）
- 某些随从"攻击时随机施放一个法术"

### 值的来源

运行时由效果设定。CARD_TAG 中无记录（0 条）。

### 生命周期

- 效果赋予时设定为 1
- 效果结束后清除

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
CAST_RANDOM_SPELLS = 437,
```

### PowerTaskList.cs — 检查是否应播放 block spells
```csharp
public bool ShouldPlayBlockSpells()
{
    if (!this.HasBlockStart()) return false;
    if (!this.IsPlayBlock()) return false;
    PowerTaskList parent = this.GetParent();
    if (parent == null) return true;
    global::Entity sourceEntity = parent.GetSourceEntity(true);
    return sourceEntity == null || !sourceEntity.HasTag(GAME_TAG.CAST_RANDOM_SPELLS);
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CANT_ATTACK | 227 | 禁止攻击——与 CAST_RANDOM_SPELLS 不同，是完全禁止攻击而非替换为法术 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 脚本数据槽——随机施法可能使用脚本数据参数 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常攻击 |
| 1 | 随机施放法术代替攻击 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | SET 端代码——哪个效果/服务端方法负责 SetTag(CAST_RANDOM_SPELLS, 1) | 客户端仅查到 HasTag 查询端 | PowerTaskList.cs 中有消费端 |
