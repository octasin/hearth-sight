# IS_USING_FORGE_OPTION (2869)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

IS_USING_FORGE_OPTION 标记当前正在使用"锻造"（Forge）选项的实体。在 `PowerSpellController.GetSpellEffect()` 方法中，用于判断应该播放哪个视觉特效。

逻辑位于 `GetSpellEffect()`（行 294）：当实体既没有使用交易（Trade）选项、也没有使用锻造（Forge）选项、也没有使用跳过（Pass）选项时，才播放默认的 play effect。如果实体拥有 IS_USING_FORGE_OPTION tag，则不播放默认效果——锻造相关的特效由方法中 `subOption >= 0` 路径处理（行 290-292），该路径通过 `GetSubOptionEffect()` 获取子选项对应的特效。

该 tag 是一个运行时布尔标记，dbf 中无记录。写入方未在客户端代码中——推测由服务端 power 脚本在触发锻造选项时设置。

### 值的来源

推测由服务端在玩家选择锻造选项时通过 power 脚本写入实体。客户端仅消费（HasTag 检查）。

### 生命周期

在锻造选项触发时被写入实体，在 `GetSpellEffect()` 中读取以决定视觉特效。写入和清除逻辑由服务端控制——当前客户端代码中仅消费（HasTag 检查），未暴露写入或重置逻辑。

## 代码引用

### PowerSpellController.cs — `GetSpellEffect()`（行：294）

```csharp
else if (!entity.HasTag(GAME_TAG.IS_USING_TRADE_OPTION) && !entity.HasTag(GAME_TAG.IS_USING_FORGE_OPTION) && !entity.HasTag(GAME_TAG.IS_USING_PASS_OPTION))
{
	result = card.GetPlayEffect(num);
}
```

消费代码：三个 HasTag 检查通过 AND 连接——只有当实体既不是交易选项、也不是锻造选项、也不是跳过选项时，才返回默认的 play effect。IS_USING_FORGE_OPTION 作为三者之一，共同控制视觉特效的选择路径。这三个 tag 的语义是对称的：分别标记不同子选项类型的激活状态。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IS_USING_TRADE_OPTION | 2045 | 同代码块内——标记交易选项激活，与 FORGE/PASS 三者并列判断 |
| IS_USING_PASS_OPTION | 3185 | 同代码块内——标记跳过选项激活，三者并列判断 |
| FORGE | 2785 | 锻造关键词——推测拥有 FORGE 的卡牌在触发锻造操作时服务端写入 IS_USING_FORGE_OPTION 标记 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未使用锻造选项——播放默认 spell effect |
| 1 | 正在使用锻造选项——播放锻造相关特效（默认 play effect 被跳过） |
