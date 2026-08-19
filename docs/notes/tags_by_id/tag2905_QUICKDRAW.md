# QUICKDRAW (2905)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 20 条记录 (CARD_TAG 19 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 19 cards

## 机制

从名称和 KEYWORD_TEXT 推断：QUICKDRAW 是"快枪"关键字 tag。根据游戏字符串定义，文本为"A bonus if this entered your hand this turn"（如果这张牌在本回合进入手牌，触发额外效果）。

tag 本身是静态关键字标记——声明"此卡牌有快枪关键字"，不执行快枪的实际游戏逻辑。触发条件判断（是否在本回合入手）和 bonus 效果的执行由服务端 power 脚本处理。

dbf 中 19 张卡牌值为 1，其中 3 条 `isReferenceTag=1`、8 条 `isPowerKeywordTag=1`。KEYWORD_TEXT 中 `GLOBAL_KEYWORD_QUICKDRAW` / `GLOBAL_KEYWORD_QUICKDRAW_TEXT` 为游戏内文本。快枪关键字首次出现在"决战荒芜之地"（Showdown in the Badlands）扩展中。（扩展归属信息来自社区知识，非客户端代码验证。）

写入方未在客户端代码中。tag 值为 dbf 静态配置，对局中不变化。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2113）
```csharp
// Token: 0x04010D97 RID: 69015
QUICKDRAW = 2905,
```

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索，客户端未找到 HasTag / GetTag / SetTag 调用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 19 | 19 张卡牌，值均为 1。`isReferenceTag=1`: 3 条，`isPowerKeywordTag=1`: 8 条 |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_QUICKDRAW` / `GLOBAL_KEYWORD_QUICKDRAW_TEXT`——"Quickdraw" / "A bonus if this entered your hand this turn." |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXCAVATE | 3114 | 枚举中位置相邻（同为 GAME_TAG.cs 末尾附近的新增 tag），同为较新的关键字机制。关联方式为位置相邻推断——两者的游戏机制无直接关系 |
