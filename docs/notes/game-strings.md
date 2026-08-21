# 游戏 Strings 文件（GLOBAL/GAMEPLAY/GLUE 家族）与 i18n 链路

游戏客户端的 locale 字符串表（i18n 资产），TSV 三列 `TAG \t TEXT \t COMMENT`。
代码不写死文案，只引用符号键，每 locale 一份文件负责把键译成当地语言——
双层键控 i18n：代码侧静态 Map（enum → 键）+ locale 侧文件（键 → 文案）。

本项目存档位置：`docs/game/game/Strings/<locale>/`（14 locale）。

格式细节：TSV 里的 `\n`/`\t` 是**字面量两字符**（反斜杠+n）非真实换行——
C# 加载层统一解码（`TextUtils.DecodeWhitespaces`，GameStringTable/DbfUtils
两调用点），Python 侧 `src/infra/strings.py` load() 已镜像（含 strip 与注释
行跳过）；dbf 字段（m_textInHand）不涉及——UnityPy 导出已是真实换行。

## 家族分文件 = 按 UI 作用域切 namespace（实测 zhCN，2026-08-22）

| 文件 | 行数 | 键空间 | 作用域 |
|---|---|---|---|
| GLOBAL.txt | 1846 | 1844 个 `GLOBAL_*` | 跨界面共享文案：选项按钮、隐私声明、职业/种族名等通用名词 |
| GAMEPLAY.txt | 526 | 515 个 `GAMEPLAY_*` + `FB_*` 等 | **对局内**文案：乱斗构筑提示、加成选择、回合提示 |
| GLUE.txt | 3886（最大） | `GLUE_*` | **局外壳**（"glue"=粘合屏）：收藏管理器、菜单、商店 |

其余家族成员：MISSION / TUTORIAL / PRESENCE / *_AUDIO（语音文本引用）、
CREDITS_*。暴雪原生 typo 一枚：GAMEPLAY.txt 内有 `GANEPLAY_*` 键（1 条）。

## 枚举翻译链（tag_enum 管线的来源）

```
GameStrings.cs:52  s_classNames: Map<TAG_CLASS, string>
    TAG_CLASS.MAGE → "GLOBAL_CLASS_MAGE"
zhCN/GLOBAL.txt    GLOBAL_CLASS_MAGE → 法师
```

管线侧（`docs/specs/schema/pg/tag_enum.md`）：enum_extractor 从 full_cs 的
GameStrings.cs 自动发现全部 `s_*Names` Map 变量，走 GLOBAL.txt 翻译链填充
tag_enum 表。GAME_TAG **枚举名**本身定义在 DLL（`GAME_TAG.cs`），不在任何
Strings 文件里——Strings 存的是翻译键值，不存代码标识符。

## 边界：卡牌文本不在这套里

卡牌描述走 dbf UberText + builder 渲染（本项目 card_text 管线）；关键词文本
走 dbf KEYWORD_TEXT 表（keyword_text 管线）。GAMEPLAY.txt 实测 0 个 KEYWORD
条目。Strings 只管 UI/系统文案。

## full_cs（键的来源侧）

`artifacts/full_cs/` = 游戏 `Assembly-CSharp.dll`
（`<install>/Hearthstone_Data/Managed/`）经 ilspycmd 的全量反编译快照，
**管线产物、每版本删空重建**（版本 `version_name+core_hash` 对账，匹配则
跳步——`docs/specs/pipeline/full_cs/spec.md`），因此几乎可视为最新的逆向
源码。GameStrings.cs、GAME_TAG.cs、EntityBase.cs 等均在其中。定性见
`docs/glossary.md` Assembly-CSharp.dll 词条。

来源: _import/claude-memory/reference_game_tag_not_in_global_txt.md（扩写，
家族作用域/翻译链/边界为 2026-08-22 实测补充，佐证见 distill-queue）
