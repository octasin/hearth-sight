# TAG_LAUNCHPAD_ABILITY (3628)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

此 tag 标记一张子卡牌（Subcard）为星舰发射台的具体"能力"选项。在炉石传说的星舰发射台（Launchpad）机制中，发射台星舰拥有多个可选的子能力/子随从，这些子选项卡牌携带此 tag 以区别于其他类型的子卡牌。

客户端中此 tag 的唯一消费是通过 `EntityBase.IsStarshipLaunchAbility()` 工具方法进行实体类型判断。该方法通过 `GetTag(TAG_LAUNCHPAD_ABILITY) != 0` 区分"星舰发射台的能力子卡牌"和"普通星舰"或"发射台本体"。

此方法与 `IsLaunchpad()`（检查 `LAUNCHPAD` tag）互补——`IsLaunchpad()` 判断实体是否为发射台星舰本体，`IsStarshipLaunchAbility()` 判断实体是否为发射台的具体能力选项。两者在 `ChoiceCardMgr` 的子选项系统中被并列使用：发射台本体标记影响选择 UI 模式（`m_isLaunchpadAbility`），而能力标记用于子选项实体本身的类型判断。

### 值的来源

dbf 无记录。推测由服务端在创建星舰发射台的子卡牌时根据卡牌数据设置。写入方未在客户端代码中。

### 生命周期

对局中不变。在星舰发射台能力卡牌创建时确定，整个对局期间此标记不变。

## 代码引用

### EntityBase.cs — `IsStarshipLaunchAbility()`（行：430）
```csharp
public bool IsStarshipLaunchAbility()
{
	return this.GetTag(GAME_TAG.TAG_LAUNCHPAD_ABILITY) != 0;
}
```

实体类型判断工具方法（行 430）。与同文件中 `IsLaunchpad()`（行 416-418）、`IsStarship()`（行 422-424）、`IsTitan()`（行 410-412）并列的实体分类方法族。此方法用于在子选项选择流程中，判断给定子卡牌实体是否为星舰发射台的"能力"选项。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LAUNCHPAD | 3563 | 发射台星舰本体标记——`IsLaunchpad()` 判断本体类型，`IsStarshipLaunchAbility()` 判断能力子卡牌类型 |
| STARSHIP | 3555 | 星舰本体标记——发射台是星舰的子类型，能力是发射台的下属选项，三者构成层级分类体系 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 非零 | 此实体为星舰发射台的能力子卡牌（发射台的具体可选能力/随从） |
| 0 或未设置 | 非发射台能力——可能是发射台本体、普通星舰组件或其他类型的子卡牌 |
