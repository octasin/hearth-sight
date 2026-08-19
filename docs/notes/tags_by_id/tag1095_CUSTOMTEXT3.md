# CUSTOMTEXT3 (1095)

## 机制

自定义卡牌文本的第三个参数。挂载在实体（Entity）上，值为实体 ID 引用。与 CUSTOMTEXT1(1093) 和 CUSTOMTEXT2(1094) 共同构成 UndatakahCardTextBuilder 的三参数系统。

层级优先级最高：如果实体拥有 CUSTOMTEXT3，则选择 key "GAMEPLAY_UNDATAKAH3"——覆盖 CUSTOMTEXT2 和 CUSTOMTEXT1 的 key 选择。

无论哪个 key 被选中，三个 tag 的值都会被读取：通过 GameState.GetEntity(tag_value) 查询对应实体，将其名称作为文本参数填入模板。如果某个 tag 值对应的实体不存在或无有效显示名，该参数位置显示 "GAMEPLAY_UNKNOWN_CREATED_BY"。

### 值的来源

运行时由服务端动态设置——通过脚本查 CARD_TAG.json 共 0 条记录，确认非 dbf 静态预定义。当 Undatakah 的战吼/亡语触发并吸收随从时，服务端将吸收到的第三个随从的 entity ID 写入此 tag。完整代码上下文见 CUSTOMTEXT1(1093) 文档。

### 生命周期

卡牌效果触发时写入，对局中不变。

## 代码引用

### UndatakahCardTextBuilder.cs — `BuildCardTextInHand()` 中的 CUSTOMTEXT3 使用（行：16-18，30，33）
```csharp
// key 选择——CUSTOMTEXT3 为最高优先级
if (entity.HasTag(GAME_TAG.CUSTOMTEXT3))
{
    key = "GAMEPLAY_UNDATAKAH3";
}
else if (entity.HasTag(GAME_TAG.CUSTOMTEXT2))
{
    key = "GAMEPLAY_UNDATAKAH2";
}
else if (entity.HasTag(GAME_TAG.CUSTOMTEXT1))
{
    key = "GAMEPLAY_UNDATAKAH1";
}

// 三个 tag 值始终被读取
Entity entity4 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CUSTOMTEXT3));
// ...
string text3 = (entity4 != null && entity4.HasValidDisplayName())
    ? entity4.GetName() : GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
```
CUSTOMTEXT3 的 key 选择优先级最高。其 tag 值作为卡牌文本模板的第三个参数（text3）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CUSTOMTEXT1 | 1093 | 同一系统：三个参数中的第一个（数据）和最低优先级（key 选择） |
| CUSTOMTEXT2 | 1094 | 同一系统：三个参数中的中间优先级（key 选择） |
| OVERRIDECARDTEXTBUILDER | — | 指定使用 UndatakahCardTextBuilder 的卡牌 |

## 值语义

**类型**：整数（entity ID 引用）

| 值 | 含义 |
|----|------|
| entity ID | 第三个被吸收随从的实体 ID，其名称作为卡牌文本参数（text3） |
| 不存在 | 参数位置显示 "GAMEPLAY_UNKNOWN_CREATED_BY"，不影响 key 选择（退至 CUSTOMTEXT2 或 CUSTOMTEXT1） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 除 Undatakah 外是否有其他 CardTextBuilder 使用 CUSTOMTEXT 系列 | 搜索范围：Assembly-CSharp 中搜索 CUSTOMTEXT1/2/3，仅找到 UndatakahCardTextBuilder.cs | — |
| 2 | CUSTOMTEXT3 的确切枚举值 | GAME_TAG.cs 中 CUSTOMTEXT3 未显式赋值，C# 枚举默认 CUSTOMTEXT1=1093 后连续 | CUSTOMTEXT2=1094, CUSTOMTEXT3=1095（推断） |
| 3 | 三个 tag 是否可能同时为空——即 Undatakah 吸收不足三个亡语随从的情况 | 代码逻辑 | 此时 key 退至 CUSTOMTEXT1（最低优先级），但仍可能三个 tag 都没有 → key 为空字符串，格式化可能产生意外输出 |
