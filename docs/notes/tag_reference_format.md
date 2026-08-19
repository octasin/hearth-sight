# keyword_text 中的 tag ID 引用格式

## `$id` 格式

部分 KEYWORD_TEXT 的描述文本中包含 `$<tag_id>` 格式的 tag ID 引用，如 `$208`。

这些引用应当在管道 Step 6 渲染时解析为对应 tag 的 `game_tag_name`（例如 `$208` → `DAMAGE`）。

## 来源

疑似来自 `Strings/zhCN/GLOBAL.txt` 中 KEYWORD_TEXT 对应的 TEXT 值。尚未在 `knowledge/game/Strings/zhCN/GLOBAL.txt`（本地数据快照）中找到实例——可能是本地快照版本较旧，或者该格式出现频率较低。

上线前应手动抽样几个 keyword_text 确认：
1. 从 `config/tag_registry.toml` 中取 `is_keyword = true` 且 `keyword_text` 非空的条目
2. 检查对应 GLOBAL.txt 原始文本是否包含 `$` 引用

## 不属于 card_text_renderer

这是 keyword_text 的运行时渲染，与 card_text_renderer（解析 `m_textInHand` 的 `$1`/`$2` 占位符）不同。card_text_renderer 的 `$` 是模板占位符（表示数值参数），而 keyword_text 的 `$id` 是 tag ID 引用。
