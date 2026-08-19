# TAG_TB_RANDOM_DECK_TIME_ID (1358)

## 机制

此 tag 用于乱斗模式（Tavern Brawl）"随机套牌保留胜者套牌"（TB_RandomDeckKeepWinnerDeck）的名字横幅展示。挂在 Player 实体上，作为纯展示用途的数字后缀。

在 `GetNameBannerOverride()` 方法中，玩家名字横幅由三部分拼接：`TAG_SCRIPT_DATA_NUM_1` 对应的英雄名 + `TAG_SCRIPT_DATA_NUM_2` 对应的附加英雄名 + 此 tag 的值作为数字后缀。当此 tag 值 ≤ 0 时不追加，值 > 0 时以空格分隔追加数值。

### 值的来源

CARD_TAG 中无记录（0 条）。值由该乱斗模式的游戏逻辑在运行时设置到 Player 实体上。

### 生命周期

在对局中由乱斗逻辑设置。客户端仅在生成名字横幅时读取。

## 代码引用

### TB_RandomDeckKeepWinnerDeck.cs — `GetNameBannerOverride()`（行：13-35）
```csharp
public override string GetNameBannerOverride(Player.Side playerSide)
{
    Player playerBySide = GameState.Get().GetPlayerBySide(playerSide);
    int tag = playerBySide.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
    int tag2 = playerBySide.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
    int tag3 = playerBySide.GetTag(GAME_TAG.TAG_TB_RANDOM_DECK_TIME_ID);
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    if (entityDef != null)
    {
        string name = entityDef.GetName();
        string str = string.Empty;
        if (tag2 != 0)
        {
            entityDef = DefLoader.Get().GetEntityDef(tag2, true);
            if (entityDef != null)
            {
                str = " + " + entityDef.GetName();
            }
        }
        string str2 = (tag3 <= 0) ? string.Empty : (" " + tag3.ToString());
        return name + str + str2;
    }
    return null;
}
```
从玩家实体读取 TAG_TB_RANDOM_DECK_TIME_ID，值 > 0 时以空格 + 数值追加到名字横幅。值 ≤ 0 时不显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | 同一方法中使用——存储主要英雄的 dbf ID，用于获取英雄名称 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 同一方法中使用——存储附加英雄的 dbf ID |

## 值语义

**类型**：数值（用于展示的时间 ID）

| 值 | 含义 |
|----|------|
| ≤ 0 | 不显示时间 ID 后缀 |
| > 0 | 将数值追加到名字横幅末尾作为后缀 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | Time ID 的具体含义（表示什么时间） | 代码仅用作显示字符串，无语义说明 | 可能是该乱斗中随机套牌切换的轮次或版本标识 |
| 2 | 此 tag 是否仅在此一个乱斗中使用 | 仅在 TB_RandomDeckKeepWinnerDeck 中找到引用 | 搜索范围限于 tag_usage_index 列出的文件 |
| 3 | tag 值的更新时机 | 客户端仅读取无设置逻辑 | 推测在乱斗轮次切换时更新 |
