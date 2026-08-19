# CUSTOMTEXT1 (1093)

## 机制

自定义卡牌文本的第一个参数。挂载在实体（Entity）上，值为实体 ID 引用。

UndatakahCardTextBuilder 使用此 tag 来构建特殊卡牌文本。该类重写了 BuildCardTextInHand()，根据 tag 的层级优先级（CUSTOMTEXT3 > CUSTOMTEXT2 > CUSTOMTEXT1）选择字符串 key，然后用 GetEntity(tag_value) 查询对应实体并获取其名称作为文本参数。

流程：
1. 检查 CUSTOMTEXT3 → 有则选 key "GAMEPLAY_UNDATAKAH3"
2. 否则检查 CUSTOMTEXT2 → 有则选 key "GAMEPLAY_UNDATAKAH2"
3. 否则检查 CUSTOMTEXT1 → 有则选 key "GAMEPLAY_UNDATAKAH1"
4. 读取 CUSTOMTEXT1/2/3 的 tag 值作为 entity ID，查实体名称
5. 如果查不到实体（null 或无有效显示名），用 "GAMEPLAY_UNKNOWN_CREATED_BY" 作为占位符
6. 用三个名称参数格式化 key 对应的字符串模板

注意：CUSTOMTEXT2 和 CUSTOMTEXT3 的 tag ID 与 CUSTOMTEXT1 连续（GAME_TAG.cs 中仅给出 CUSTOMTEXT1=1093，随后是 CUSTOMTEXT2、CUSTOMTEXT3 枚举项）。CARD_TAG.json 中该 tag 有 0 条记录，说明值不是 dbf 静态预定义的，而是在游戏运行时由服务端根据卡牌效果动态设置（如 Undatakah 的战吼/亡语触发后写入吸收到的随从 entity ID）。

### 值的来源

dbf 静态数据定义（或服务端设置）。客户端代码中未找到 SetTag 调用。

### 生命周期

卡牌初始化时加载，对局中不变。

## 代码引用

### UndatakahCardTextBuilder.cs — `BuildCardTextInHand()`（行：13-41）
```csharp
public override string BuildCardTextInHand(Entity entity)
{
    string key = "";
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
    Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CUSTOMTEXT1));
    Entity entity3 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CUSTOMTEXT2));
    Entity entity4 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.CUSTOMTEXT3));
    string text = (entity2 != null && entity2.HasValidDisplayName())
        ? entity2.GetName() : GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
    string text2 = (entity3 != null && entity3.HasValidDisplayName())
        ? entity3.GetName() : GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
    string text3 = (entity4 != null && entity4.HasValidDisplayName())
        ? entity4.GetName() : GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
    string text4 = TextUtils.TryFormat(GameStrings.Get(key), new object[] { text, text2, text3 });
    return TextUtils.TransformCardText(entity, text4);
}
```
CUSTOMTEXT1 作为三个备选 key 中的最低优先级。但无论选哪个 key，三个 tag 的值都会被读取并用于文本参数（entity2/entity3/entity4）。key 决定模板，tag 值决定填入模板的实体名称。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CUSTOMTEXT2 | 1094 | 同一 CardTextBuilder 中层级更高（优先级 CUSTOMTEXT3 > CUSTOMTEXT2 > CUSTOMTEXT1），同时作为第三个参数来源 |
| CUSTOMTEXT3 | 1095 | 同一 CardTextBuilder 中层级最高，同时作为第四个参数来源 |
| CARDTEXT | 184 | CardTextBuilder 体系中 CUSTOMTEXT 系列的上位 tag |
| OVERRIDECARDTEXTBUILDER | — | 指定哪个 CardTextBuilder 类处理卡牌文本 |

## 值语义

**类型**：整数（entity ID 引用）

| 值 | 含义 |
|----|------|
| entity ID | GoState.GetEntity(ID) 查询到的实体，其名称作为卡牌文本参数填入模板 |
| 不存在 | 不影响 key 选择（走更低优先级），但对应参数位置显示 "GAMEPLAY_UNKNOWN_CREATED_BY" |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 除了 Undatakah 外是否有其他卡牌/CardTextBuilder 使用 CUSTOMTEXT 系列 tag | 仅搜索到 UndatakahCardTextBuilder.cs 一个消费端 | 搜索范围：Assembly-CSharp 的 4093 个 .cs 文件中搜索 CUSTOMTEXT1 名称 |
| 2 | CUSTOMTEXT2=1094、CUSTOMTEXT3=1095 的具体枚举值 | GAME_TAG.cs 中 CUSTOMTEXT2 和 CUSTOMTEXT3 未显式赋值（隐含连续），需确认 | C# 枚举默认连续：CUSTOMTEXT1=1093 → CUSTOMTEXT2=1094 → CUSTOMTEXT3=1095 |
| 3 | CARD_TAG 有 0 条静态记录——确认 tag 值在运行时由服务端动态分配而非 dbf 预定义 | 搜索范围：`_query_card_tag.py` 返回 count=0 | Undatakah 吸收亡语随从时，服务端将随从的 entity ID 写入 CUSTOMTEXT1/2/3，这解释了为什么静态 dbf 中没有记录 |
