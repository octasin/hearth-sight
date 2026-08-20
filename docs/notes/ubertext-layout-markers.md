# UberText 排版标记：[x]/[b]/[d]/_ 语义

炉石客户端文本引擎（`Blizzard.T5.UberText.Runtime.dll`）的方括号/下划线标记体系。
2026-08-21 反编译+语料实证（oracle 实验判例，含两次纠错——初版"折叠成一行"/"强制断词"
叙事均被反例检验推翻，方法论见 decisions/…/2026-08-21-evidence-grading-discipline.md）。

## 词表与语义

| 标记 | 语义 | 证据 |
|---|---|---|
| `[x]` | **手动排版模式声明**：置于开头（98.3% 在位置 0），关掉此后 CanWrapBetween 自动断词换行；文本自带显式 \n（99.1%），作者手工断行，超宽走 ForceWrapLargeWords/缩字兜底 | L1 UberTextLineWrapper.BreakStringIntoWords:295（flag2 门控）+ L2 enUS v322 6009 处位置分布 |
| `[b]` | **无空格文字的词界标记**（thTH 19k/jaJP）：泰文日文无空格，作者标词界供换行；是断行**机会**非强制断行 | L1 同上 :284（切词出列）+ L2 样本 `ศัตรู[b]หนึ่งตัว`、`悪魔を[b]1体` |
| `[d]` | **德语复合词内断点**：deDE 873 处全在复合词内部 | L2 样本 `statt[d]dessen`、`Feuer[d]falken`、`aus[d]spielt`、`Magma[d]wüter` |
| `_` | **硬空格**：渲染为空格（RemoveLineBreakTagsHardSpace）且不给断行机会（CanWrapBetween 中 IsWhiteSpace('_')=false） | L1 UberText.cs 双处 + L2 plPL `Zadaj_$3_pkt.` 数字单位不拆行 |

## 为什么历次调查找不到清理点

引擎按**单字符**解析标签（UberText.cs:2982 `IsValidSquareBracketTag`：`ch=='b'||'d'||'x'`），
全游戏 125 个程序集不存在 `"[x]"` 字符串字面量（UTF-16 字节扫描证实）——字面量检索必然
落空。**教训：字符级解析的标记在二进制里无字面量形态，找"神秘清理"先定位引擎再读解析器。**

Assembly-CSharp 仅有 3 处 `Replace("[x]","")`（引用型组装路径 ReferenceScriptDataNum1(x2)
EntityPower，剥离其他卡文本时用）——非通用显示清理。

## 本仓三输出的处理规范（decisions/…/2026-08-21-card-text-renderer-fidelity-fixes.md）

- `export_text` **保留**全部标记（AlphaTool 注入后走引擎渲染被正常消费，还原游戏排版）
- `html_text`/`plain_text` 剥 `[x][b][d]`、`_` 转空格（web 显示，`strip_layout_markers`）
- zhCN 天然免疫（CJK 逐字可断，无空格分词/复数/硬空格需求），enUS 近零（1 张 [d]）

## 反编译复现命令（行号引用的再生方式）

```
ilspycmd "D:\game\Hearthstone\Hearthstone_Data\Managed\Blizzard.T5.UberText.Runtime.dll" -p -o <outdir>
```

本文行号（UberText.cs:2982、UberTextLineWrapper.cs:284/295 等）指向该产物。
