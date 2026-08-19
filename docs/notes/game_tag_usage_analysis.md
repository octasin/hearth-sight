# GAME_TAG 客户端用法分析方法论

基于 2026-06-27 对 30 个 tag 的实际分析经验总结。

## 分析管道

```
GAME_TAG.cs (枚举定义)
    → EntityBase.cs (wrapper 方法: HasTag/GetTag)
        → Entity.cs (实时 tag 变更处理: SetRealTime*)
            → Card.cs (视觉状态管理: OnTagChanged → SpellType)
                → Actor.cs (最终渲染: ActivateSpell/DeactivateSpell)
```

### 还有两条旁路
- **TagVisualConfiguration.cs** — 自动化视觉管线：tag 变更 → TagVisualActorStateFunction → Card handler
- **TriggerSpellController.cs** — 触发器视觉映射：trigger keyword tag → SpellType

## 搜索方法

### 最有效的 grep 模式（按优先级）

| 优先级 | 模式 | 示例 | 用途 |
|--------|------|------|------|
| 1 | `\.TAG_NAME\b` | `\.TAUNT\b` | 通过枚举访问的直接引用（最干净） |
| 2 | `HasTag\(GAME_TAG\.TAG_NAME\)` | `HasTag(GAME_TAG.TAUNT)` | 绕过 wrapper 的直接 tag 查询 |
| 3 | wrapper 方法名 | `HasTaunt\(\)`、`IsFrozen\(\)` | 通过 EntityBase 的业务逻辑查询 |

### 应避免的模式
- **纯名称搜索**（`TAUNT`、`CHARGE`）：会匹配注释、SpellType 枚举、类名等大量噪声
- **跨所有 .cs 文件盲搜**：先用 `files_with_matches` 缩小范围，再针对性读取

## 用法分类维度

### 四层分类法

| 层级 | 标志 | 客户端可见的表现 |
|------|------|-----------------|
| **game_logic** | EntityBase wrapper + 条件判断 | 影响攻击/目标选择/状态计算（如 `GetTauntCounts()`、`TotalSpellpower()`） |
| **ui_presentation** | Actor.cs / Card.cs + SpellType | 有视觉法术（边框、光环、动画）、钻石帧抑制 |
| **card_text** | TutorialKeywordManager / TooltipPanelManager | 关键字工具提示、卡牌文本生成 |
| **data_only** | 仅在 GAME_TAG.cs 定义 | 客户端不读取——纯网络序列化透传 |

### 判断 tag 是否被客户端真正使用的决策树

```
tag 出现在 EntityBase wrapper 方法中？
  ├── 是 → 出现在 Card.cs / Actor.cs / InputManager.cs 中？
  │   ├── 是 → game_logic 或 ui_presentation（寻找具体条件判断）
  │   └── 否 → data_only（wrapper 存在但无消费者）
  └── 否 → 搜索全量 .cs 文件
      ├── 仅 GAME_TAG.cs → server_side
      └── 有引用但无 wrapper → 可能是新 tag 或间接使用
```

## 关键 Hub 文件

| 文件 | 行数 | 核心作用 |
|------|------|---------|
| `EntityBase.cs` | ~1500 | 所有 wrapper 方法（`HasTaunt()`、`IsFrozen()` 等）；`GetPrioritizedBaubleSpellType()` 视觉优先级 |
| `Entity.cs` | ~4000 | 实时 tag 变更（`OnRealTimeTagChanged`）；仅 IMMUNE/DIVINE_SHIELD/SPELLPOWER 有专用实时 handler |
| `Card.cs` | ~10500 | 巨大的 `OnTagChanged()` if-else 分发器；`ShowExhaustedChange()`、`ToggleDeathrattle()` 等视觉方法 |
| `Actor.cs` | ~7500 | 最终渲染决策——钻石帧检查、法术激活/停用 |
| `TagVisualConfiguration.cs` | ~500 | 自动化配置管线——tag → TagVisualActorStateFunction → Card handler |
| `RewindGameSpellController.cs` | ~250 | `GetPriorityTagsList()`——回放同步所需的高优先级 tag 列表 |
| `InputManager.cs` | ~5000 | 预测性 tag 设置（EXHAUSTED）、目标选择流程 |
| `TooltipPanelManager.cs` | ~2500 | 关键字工具提示特殊覆盖（Battlegrounds 变体、多值处理） |
| `TutorialKeywordManager.cs` | ~150 | 教程模式关键字面板注册表 |
| `AlphaTool.cs` | ~800 | 收藏浏览器中的视觉激活（参考级 UI） |

## Tag 设计模式

### 1. Wrapper-Proxy 模式
EntityBase 为每个 tag 定义语义化方法，调用方不直接接触 `GAME_TAG` 枚举：
- `IsFrozen()` → `HasTag(GAME_TAG.FROZEN)`
- `HasCharge()` → `HasTag(GAME_TAG.CHARGE)`
- `CanBeTargetedBySpells()` → `!HasTag(CANT_BE_TARGETED_BY_SPELLS) && !HasTag(UNTOUCHABLE)`

### 2. 关键字 vs 状态分离
多个 tag 成对出现——一个标记卡牌"有该能力"，一个标记实体"处于该状态"：
- FREEZE (208, 关键字) vs FROZEN (260, 状态)
- OVERLOAD (215, 关键字) vs OVERLOAD_OWED (运行时状态)
- CHOOSE_ONE (443, 关键字) vs CHOOSE_BOTH (运行时选项)

### 3. Non-Keyword 变体
部分能力有 `NON_KEYWORD_` 复本——效果相同但不显示关键字工具提示：
- `NON_KEYWORD_CHARGE` (3968)
- `NON_KEYWORD_POISONOUS` (1944)

### 4. 实时缓存模式
只有 IMMUNE 和 SPLLPOWER 有专用的 `SetRealTime*` / `GetRealTime*` 缓存——每帧高频查询的性能优化。

### 5. Tag-to-Visual 管线
三层自动化：
1. TagVisualConfiguration 注册 tag → 视觉函数映射
2. Card.cs handler 在 tag 变更时被调用
3. Actor.cs 执行 SpellType 法术（BIRTH/DEATH/IDLE）

## 经验法则

1. **RewindGameSpellController 的优先级列表是客户端重要性的强信号**——被列入的 tag 对视觉回放正确性至关重要
2. **有 SpellType 对应项 = 有客户端视觉**——检查 SpellType 枚举是否包含同名成员
3. **tag ID 越小 ≠ 客户端使用越丰富**——TAUNT (190) 是最丰富的，但同期的 CANT_BE_DESTROYED (247) 完全无客户端引用
4. **Battlegrounds tag 通常在 BaconDisplay.cs 中有特殊处理**——独立于标准模式的视觉管线
5. **Entity.cs 的 OnRealTimeTagChanged 中的显式 case 分支 = tag 有实时性能需求**——大部分 tag 走通用 default 分支
