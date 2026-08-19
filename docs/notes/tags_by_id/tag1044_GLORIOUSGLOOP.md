# GLORIOUSGLOOP (1044)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` -- 0 records | `_query_card_tag.py` -- 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

GLORIOUSGLOOP 是一个纯视觉特效 tag。客户端在 Player.OnTagChanged 中检测该 tag 的变化，触发英雄卡牌上的 SpellType.GLORIOUSGLOOP 视觉特效播放。该 tag 不驱动任何游戏逻辑——它仅用于客户端视觉表现。

dbf 无记录——该 tag 是纯运行时标记，值的写入方未在客户端代码中暴露，推测由服务端在对局中设置以触发客户端特效。

## 代码引用

### Player.cs — `OnTagChanged()`（行：1290）

```csharp
if (tag == GAME_TAG.GLORIOUSGLOOP)
{
    Card heroCard6 = this.GetHeroCard();
    this.ToggleActorSpellOnCard(heroCard6, change, SpellType.GLORIOUSGLOOP);
    return;
}
if (tag != GAME_TAG.WHIZBANG_DECK_ID)
{
    return;
}
```

该代码在 Player 的 OnTagChanged 中：当 GLORIOUSGLOOP tag 发生变化时，获取当前玩家的英雄卡牌并调用 `ToggleActorSpellOnCard` 播放/停止 SpellType.GLORIOUSGLOOP 视觉特效。这是典型的 enum_only 消费模式——通过 `tag == GAME_TAG.X` 分支触发客户端视觉响应，而非通过 HasTag/GetTag 读取值。

## 关联 tag

无明确关联 tag。GLORIOUSGLOOP 在客户端代码中独立使用，未与其他 tag 协同。

## 值语义

**类型**：布尔（推测，从名称和使用模式推断）

| 值 | 含义 |
|----|------|
| 0 | 不显示 Glorious Gloop 特效（默认，推测） |
| 1 | 在英雄卡牌上显示 Glorious Gloop 视觉特效（推测） |

dbf 无记录——纯运行时 tag，值不由卡牌数据预设，仅在对局中由服务端动态设置。消费端通过 `tag == GAME_TAG.GLORIOUSGLOOP` 模式匹配（而非读取 tag 值），以上值含义基于名称和使用模式推断。
