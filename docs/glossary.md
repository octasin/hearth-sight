# glossary — 项目术语表

规则（见 docs/AGENTS.md）：引入新持久概念先入册；首次使用处链接词条；禁止同义别名；
改义 = 改词条 + 受影响文档同一提交。状态：active（使用中）/ retired（已废，留条目防复活旧义）。

## 记忆与治理

### 端口（port）
C# CardTextBuilder 逻辑到 Python renderer 的移植层。本项目中"端口"**永远**不是网络端口。
易混：端口新鲜度（不变量，见下）、移植（动作）、oracle（对照基准）。
详见 decisions/…/2026-08-20-card-text-port-freshness-gate.md

### 端口新鲜度（port freshness）
不变量："卡图导出烙入的文本 = 已确认端口的输出"。由消费端三查在动作发生点校验。
易混：基线锚定（机制之一）、覆盖率确认位（放行钥匙）。

### 覆盖率确认位（ported_for_version）
builder_coverage.toml `[metadata]` 的人工移植确认位，匹配当前版本即前滚基线放行。
易混：pending（它是"没确认"的状态）。

### 欠账锚点（pending manifest）
`card_text_cs/pending_changes.toml`——机器可读的未移植债务，管线 fatal 时落盘。
易混：question 卡（开放问题欠的是"人拍板"，pending 欠的是"移植"）。

### 基线锚定 / 前滚（baseline anchor / advance）
card_text_cs 基线只在移植确认后推进，绝不在"观察到"时推进——防旧 renderer 静默渲染新数据。

### 日志三分（log three-roles）
过程日志（轮转 5 份）/ 证据（`logs/card_image/v<版本>/<run>/`，版本寻址永不覆盖）/
运行摘要（`runs/*.toml` 追加档案）。三者的析义见 decisions/…/2026-08-20-card-image-log-three-roles.md

### 三个状态物
state.toml（当前指针，覆盖写）≠ runs/ 档案（运行历史，追加）≠ checkpoint（断点续跑，成功即删）。

### 三写者活数据
config/ 的 tag_registry 等：管线再生成 + Web 编辑 + 人工共写，`.old.toml` 为运行时一代兜底，
git 为跨版本历史。易混：builder_coverage 也是 registry 但属**权限表**（人写管线读，无再生成）。

### 收割 / 冷冻 / 蒸馏
`_import/` 冷冻区（只进不出只删不改，豁免校验）→ 蒸馏（分流到 notes/decisions/AGENTS）→ 删源。

### 同一提交纪律（same-commit）
非平凡变更与对应记录（decision/spec）同提交；讨论场景的翻译是"拍板即成文"。

### 事实就地改写 / 禁追加历史
已落地记录的事实（路径/默认值）直接改写原句；"YYYY-MM-DD 更新"式补丁段是反模式。

### 负面经验标注
Consequences 末尾的 `不适用范围:`（有证据的不适用）与 `约束:`（前提性成立）——防"没成功"泛化成"不行"。

### 取代合并（consolidation）
旧条目被完全取代可并入新条目后删，须保独特理由 + 修入链；部分取代保留互链。

### 左值 / 右值（搜索语法）
搜索单元 `左值:右值` 的两半：冒号前的**左值**是字段名（中/英/别名均可），
经四层注册表查找链解析为具体字段；冒号后的**右值**是该字段的值表达，
**合法形式由左值查得的字段类型决定**——这种跨左值→右值的类型依赖是
lark 否决的理由之一（文法表达不出上下文约束，见
decisions/…/2026-07-30-search-two-pass-no-lark.md）。无冒号的单元整体视为
fulltext。**hop 单元** `card_id->条件` / `card_id<-条件` 顶层无冒号结构：
箭头左侧是跳转限定器——**card_id 型 tag**（值指向另一张卡，不走字段查找
链），右侧递归为完整单元——左值/右值是内层单元的属性
（`英雄技能牌->费用:>5` 的左值是`费用`）。箭头记法仅取对称形式，方向
直觉与 forward/backward 语义的对应并不精确；且用户本意模型是
`「card_id->某属性」:「具体内容」`（跳转链+属性共同构成左值），实现做成
了嵌套单元递归——两处均为当年妥协（详见 specs/web/search/condition.md
resolve 节）。

### 腐化（decay）
现状句对所指（代码/数据/版本/架构前提）的断言随所指漂移而失真，且文档不自带
失效信号——危险在静默失真而非错误本身。对策三级：门禁同步保不腐（specs
same-commit）/ 腐化可见（快照带日期+版本、卡片保鲜、freshness 报告）/ 禁装
（卡片只装意图）。**记述与效力之分**：裁决的历史记述（当时为何这么裁）不腐；
裁决的效力（今天仍适用）会随前提漂移腐化——对抗方式是反转新开条、rejected
存留判据（"仍在阻止可信重犯"）、`约束:` 点名前提，而非改写记述。判例：
claude-memory web_shutdown 条目前提死于连接池上线而无任何信号。

### 机制优先于纪律
每条纪律是待机制化候选；机制化不了的目标从"不腐"降为"腐化可见"。
详见 decisions/…/2026-08-19-mechanization-over-discipline.md

### 证据分级（L1/L2/L3）
调查/考古类结论的入账门槛：L1 代码实证（文件:行）/ L2 数据实证（查询+数字）/
L3 叙事推断——须过**反例检验**（先写"若我错数据应呈现 X"再查 X）才可进结论区，
提不出反例标"未经对抗审查"。
易混：机械验证（机器产物，不属分级管辖）；oracle 参照计算（机械验证的工具化形态）。
详见 decisions/…/2026-08-21-evidence-grading-discipline.md

### 卡片 / 判据 / 卡点 / 解锁条件
todo/ 工作卡：task 必有**判据**（可核验完成标准），question 必有**卡点**（为何定不了）+
**解锁条件**（什么输入能回答它）。卡片只装意图不装事实；完成即删文件。**批次卡**：强关联工作项共卡的形态——
编号清单、逐项"已落 + decision 链接"（每项一提交一 decision）、全落即删
（判例：W3 余项卡 46570b9）。

### 镜像 / 部署源（sql 三分）
`sql/schema/` 镜像 DDL（对账基准，**永不执行**，契约"文件⊆库"+dynamic-columns 豁免）≠
`sql/functions/` 部署源（幂等可执行，apply 显式部署）≠ specs 表文档（语义）。
详见 sql/README.md

## 领域

### dbf_id
卡牌的整数身份：CARD.asset 的 `m_ID`、CARD_TAG/CARD_SET_TIMING 的 `m_cardId`；dbf.unity3d
内部引用一律以它为索引。严谨名是 db_id，社区习惯已叫 dbf_id（从众）。PG 中的负数 =
合库时给无 dbf_id 的卡分配的**稳定合成 id**（-1..-7，附魔/衍生/占位类如 CS2_103e、
PlaceholderCard，同 guid 跨版本恒定）。易混：guid（字符串身份；裁决以 dbf_id 为准）。

### guid
卡牌的字符串身份（如 `HERO_01`），存 CARD.asset 的 `m_noteMiniGuid`；dll 与其他
unity3d 文件以它引用卡牌。社区亦称 card_id。裁决规则：跨版本 dbf_id 与 guid 对不上时，
视为 guid 变更、dbf_id 不变。实例（活库全版本查证共 85 例）：皮肤重组（DS1h_292→
HERO_05bp 一族）、dbf_id 复用转生（43310 于 11.0→13.0 间 LOOT_058→TRL_343）、
拼写修正（FB_Duelers_Discover→FB_Duellers_Discover）、旧版标记（→TB_CoOp_Mechazod_OLD）。
易混：dbf_id。

### Assembly-CSharp.dll
游戏主逻辑程序集（口语"dll"即指它）。反编译全量快照 = `artifacts/full_cs/`（管线
full_cs 产物），CardTextBuilder 子集基线 = `artifacts/card_text_cs/`。

### 版本（version_name + core_hash）
游戏版本的唯一身份。**版本双轨**：部分模块取 PG 最新 version 行、部分从游戏文件现算
（product.db + core_hash），两轨不一致时行为分叉——已知设计债（W3）。
core_hash 存在的史实依据：历史上出现过**版本号完全相同（含 build 号）的热修补丁**——
游戏版本更新后约一小时追加的进击补丁，version_name 无法区分，故以文件内容摘要为第二身份。

### 渲染覆盖（render override）
change_card.json 的 cardText / tags / text_builder_type 三字段，注入游戏进程后渲染。
**图面文字 = card_text 管线的 zhCN export_text**（brace_escape 后）——card_text 是 card_image
的内容级依赖，不只是判变信号。

### 判变四维
增量导出范围判定：新卡 / card_tag diff / m_name diff / card_text.export_text diff。

### previous/ 与 v\<version\> 归档
previous/ 只有变更卡旧图（diff 视图用，**不是档案**，finalize 时按转移标记重建）；
v\<version\>/ 是版本定址的全量归档（游戏更新后**不可重产**）。

### TRUNCATE 型 / 分区型 / pipeline_meta

### 复合字段 vs 复合类型（消歧）
同词根两层概念。**复合字段**是字段层：三层字段体系中间层，多个来源按
composites.toml 的 sources 规则拼装出的虚拟字段（record/composite.py
`@resolver` 现算，搜索侧同源消费）。**复合类型**指 locale_text（PG 用户
定义复合类型，一列打包 14 locale，`sql/types/locale_text.sql`）——存储层
概念，下游代价见 pg-pitfalls。用户定性（2026-08-22）：复合字段的来源
**不会**用到复合类型列——这个组合在实践中不出现；文档写全称，不裸写"复合"。
表的三种判新形态：TRUNCATE+INSERT（无版本列，靠 pipeline_meta）/ version_id 分区 /
meta 表登记 version_name+core_hash。

## 状态：retired（防旧义复活）

### ccb codegen（已废 2026-08-20）
管线内无人值守 AI 改 renderer 的旧机制。禁止任何"恢复 ccb"的提议不经 decision 直接实现。
### reference/sandbox/output 三层 lab（已废 2026-08-20）
按代码稳定性的旧 lab 分层，被课题制实验协议取代。
### TODO 单文件（已废 2026-08-19）
平铺勾选列表，被卡片区+生成视图取代。
