# RACE_ALSO_UPDATE_COUNT (4816)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

RACE_ALSO_UPDATE_COUNT 是"种族计数同步更新"标记。客户端代码在 Card.cs 的 tag 变更处理链中将其列为可识别的 tag 类型——当 tag 匹配时跳转到 `IL_7C9` 继续执行后续 UI 更新逻辑（而非像其他未处理 tag 那样跳到 `IL_A24` 跳过所有处理）。

从名称推断：此 tag 与随从种族（Race）计数更新有关。"ALSO"暗示当一个实体的种族被修改时，此 tag 确保相关计数（如场上某种族随从数量）也同步更新。dbf 中无任何记录——此 tag 不在卡牌静态数据中，为纯运行时 tag。

## 代码引用

### Card.cs — tag 变更处理链（行：3505-3513）
```csharp
else if (tag != GAME_TAG.DISPLAY_ENTITY_ON_MOUSEOVER)
{
	if (tag != GAME_TAG.BACON_AWAITING_HAND_PROTECTED_SPAWN)
	{
		if (tag != GAME_TAG.RACE_ALSO_UPDATE_COUNT)
		{
			goto IL_A24;
		}
		goto IL_7C9;
	}
```
RACE_ALSO_UPDATE_COUNT 出现在三层嵌套的不等判断链中：
- `tag == DISPLAY_ENTITY_ON_MOUSEOVER`：走上层 else 分支（跳过）
- `tag == BACON_AWAITING_HAND_PROTECTED_SPAWN`：走中层 else 分支（有专门处理）
- `tag == RACE_ALSO_UPDATE_COUNT`：走 `goto IL_7C9`（继续执行后续 UI 更新逻辑）
- 都不是：`goto IL_A24`（跳过所有处理）

这说明 RACE_ALSO_UPDATE_COUNT 变更时需要触发某种 UI 响应（`IL_7C9` 后续逻辑会刷新相关显示），而非简单跳过。

### GAME_TAG.cs — 枚举定义（行：737）
```csharp
RACE_ALSO_UPDATE_COUNT = 4816,
```

## 关联 tag

无明确关联 tag（dbf 无记录，代码引用仅 enum_only 无法追踪到其他 tag 交互）。

## 值语义

客户端代码不直接读取此 tag 的值——仅在变更通知链中检查是否匹配此枚举。dbf 无记录，值语义完全由服务端定义。推测为运行时计算值（可能记录需要同步更新的种族种类或数量）。
