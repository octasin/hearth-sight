# LETTUCE_CURSED_ABILITY_VISUAL (2381)

> **Tier 2** / **三无 tag** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录 | `_query_card_tag.py` -> 0 cards

## 机制

三无 tag：无客户端消费代码、无 dbf 记录、无 KEYWORD_TEXT 字符串。从名称推断：此 tag 控制炉石佣兵战纪（Lettuce/Mercenaries）模式中被诅咒技能（Cursed Ability）的视觉特效显示。CURSED_ABILITY_VISUAL 结合了"被诅咒"状态与"视觉"提示——推测当佣兵的技能被诅咒效果影响时，此 tag 驱动对应的 UI 视觉效果（如技能图标变暗、边框特效等）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：2095）
```csharp
LETTUCE_CURSED_ABILITY_VISUAL = 2381,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CURSED_ABILITY | -- | 同类推测——佣兵模式中被诅咒技能的状态 tag，与视觉 tag 配对使用（一个管状态，一个管表现） |
