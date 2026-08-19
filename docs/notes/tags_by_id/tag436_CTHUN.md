# CTHUN (436)

> **数据状态**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 1 条 KEYWORD_TEXT 记录 | `_query_card_tag.py` → 0 条记录

## 机制

此 tag 是"克苏恩"（C'Thun）体系的关键词标记。在 KEYWORD_TEXT 中定义为 `GLOBAL_KEYWORD_CTHUN`，是用于卡牌文本显示和关键词提示的 tag。

克苏恩是上古之神传说卡牌，围绕它有一整套"教徒"卡牌，效果为"使你的克苏恩获得 +X/+X（无论它在何处）"。这些 buff 效果通过服务端修改克苏恩实体的属性实现，此 tag 用于标记与克苏恩体系相关的卡牌，以便客户端在卡牌文本中正确显示关键词提示。

此 tag 在客户端 C# 代码中无任何 HasTag/GetTag/SetTag 调用，仅存在于枚举定义中。克苏恩 buff 的计数和结算逻辑推测完全由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
CTHUN = 436,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYED_CTHUN_EYE | 1764 | 克苏恩体系——标记是否打出克苏恩之眼 |
| PLAYED_CTHUN_BODY | 1766 | 克苏恩体系——标记是否打出克苏恩之身 |
| PLAYED_CTHUN_MAW | 1768（推测） | 克苏恩体系——标记是否打出克苏恩之口 |
| PLAYED_CTHUN_HEART | 1769（推测） | 克苏恩体系——标记是否打出克苏恩之心 |
| PROXY_CTHUN_SHATTERED | 1768 | 克苏恩体系——标记代理克苏恩是否被粉碎 |

## 值语义

此 tag 的值语义在客户端代码中不可确认。推测由服务端管理。
