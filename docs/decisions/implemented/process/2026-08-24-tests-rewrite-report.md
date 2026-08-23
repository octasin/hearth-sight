# Decision: tests 重写战役报告——病理清单与判例蒸馏

Status: implemented

## Problem

战役（2026-08-23 tests-rewrite-campaign）以 specs/decisions 为意图源普查式重写全部
54 个测试文件。台账（docs/_import/legacy-tests/LEDGER.md，git-ignore 区）承担逐文件
分类与六批复核流水，按约定"蒸馏完即删"——本报告是台账的 git 化归宿：病理清单、
判例与数字在此沉淀，细节以 git 历史（各批提交）与 specs 为准。

## Decision

战役按决策执行完毕；战果与沉淀如下（病理清单与判例为正文）。

- **54/54 文件换入 + 1 新文件**（test_special.py，special.py 解析器零覆盖补齐）；
  test_compute.py 例外（死代码嫌疑挂裁决卡 todo/2026-08-24-infra-compute-dead-code）。
- **总量 1272 → 1212**（-60）。下降全部来自清理：死代码测试（search.py 死代码 trio
  旧 20 条）、同义反复与空洞（singleton/stdlib 机器语义/白盒注入重复）、合并损耗
  （布尔六连参数化）；新增覆盖约 +90 条（空洞补齐三批件 + build_where 顶层 +
  diff_html_text 全套 + discover_maps + verify_indexes amcheck/REINDEX 等）。
- 六批独立 subagent 复核全过（pipeline 三批 + server + infra + 收官批），突变验证
  累计 42 点全红、2 处防线缺失当场修复（tag_enum 升序注入同向、card_text gate
  off-by-one）；隔离性实测（收官批）证明受控套件真正路由。
- spec hop 四案闭环（见判例准绳）；src 侧修复：diff.py docstring 与代码相反、
  search.py 死代码 139 行删除（用户裁决）。

## 病理清单（legacy 测试的八类病，重写判据）

1. **_Fatal 替换 hack**——lambda/mock 替换 tracker.fatal 再断言，绕开真 fatal
   （真 fatal 即 sys.exit，raises(SystemExit) 可直接捕）。pipeline 批 7/7 文件；
   infra 批 2 处；card_image 1 处。判例：一律弃。
2. **编排回避**——聚集纯函数，系统性绕开 run()/write()/顶层组装。标本：
   _process_groups 死代码带 KeyError bug 从未炸出（零调用）、special.py 整文件
   零覆盖、build_where 顶层零覆盖、_load/_ensure_loaded 构建路径被白盒注入绕开。
3. **反向断言**（裸 try/except pass）2 处（pipeline 校准批）；**弱断言/犹豫注释**
   （len>=4 "possibly race"、'想不通就 not None'）各 2 处。
4. **mock 过度**——三连 patch 绕真哨兵、整模块 MagicMock 替 dbf、全局 patch
   Path.read_text 改真状态（pipeline 批）；`mock.start()` 无还原泄漏 3 处（收官批）。
5. **测 mock**——patch 掉被测逻辑本身再断言 mock 行为（set_registry reload 的
   patch _load 塞数据）。
6. **配置数据耦合**——断言绑真 config TOML 文案（diff/history 元数据、parser 全部
   92 条）。根治设施：**受控 registry 套件**（tests/search/conftest.py——真类新
   实例 + 受控 TOML/PG 数据 + 14 patch 点，活数据漂移免疫实测）。
7. **碰巧绿**——靠数据巧合不打 PG（history 集成测试靠 tag 48 恰为 scalar）。
   与 6 同根：环境依赖未显式控制。
8. **hop 型**（编码从未存在的意图）——本战役 0 起（search hop 三条已在 W3 ⑪
   提前清剿）；"测死代码"是其变体（search.py trio 旧 20 条、compute.py 50 条）。

## 判例准绳（战役沉淀，供后续引用）

- **spec hop 裁决准绳**：spec 声明未实现行为时，先问"补上会改变使用者决策吗"，
  而非"spec 是否权威"——四案（tag_code_refs 200 行上限 / card_snapshot record
  skipped / tag_registry 第三种文案 / search.py 死代码删除）均落代码现状侧。
- **真 fatal 即 sys.exit**：fatal 的测试断言直接 raises(SystemExit)，不 mock。
- **哨兵按实例隔离**（InfraModule 契约）：跨实例判定 is_error 恒 False——错误分支
  测试须与产出哨兵的同一实例对账（core_hash helper 返回 (实例, 结果) 判例）。
- **受控数据三要求**：真类新实例（非 MagicMock）、patch 点覆盖被测路径全部引用
  （含函数内延迟 import）、区分值实验证非"受控值恰等于活值"假绿。
- **复核产出物**：突变验证清单 + 防线缺失即修复并自证红；台账行内数字以
  pytest 收集数为准（本战役 3 处手数错误均由复核捕获）。

## 保留的标杆（未达病理标准、原样保留的 legacy）

base（哨兵边界全集）、tag_values（真值表全锁 + 改写条件）、card_record_tags
（随 decision 新写）、search parser/sql_builder 纯函数层（W3 ⑪ 后的高质量）、
pg 生命周期、registry_guard 接线、text_diff 引擎、scripts 三件。

## Alternatives considered

**保留台账为永久文档。** 违背"蒸馏完即删"约定——台账是工作流水，与报告重复的
事实是维护负担（dsh 生成索引判例）；细节的可追溯性由 git 历史与各批提交信息承担。

## Consequences

- 基线行刷新为 1212@2026-08-24（AGENTS.md）；docs/_import/legacy-tests/ 副本与
  台账删除，永久档案 = git 提交 ef54802（legacy 全集）与本报告。
- test_compute.py 与 compute.py 的死代码裁决仍挂起（裁决卡在 todo/），换入暂停
  状态随裁决推进。
- 观察级欠账收口（2026-08-24 追记）：tag_code_refs 两处边界已补测（合并间距
  差 2 含侧/差 3 外侧 + 非 => 行无 scope 反向）；m_textInHand"分歧"系登记错误
  ——批 3 时 spec 已改防御分支措辞、代码 isinstance 分支与测试（test_card_text
  "防御分支"条）俱在，实为已闭环；唯 card_text 门禁先于幂等跳步的顺序盲区
  注记化（test_card_text.py 头部"已知盲区"，待下次变更补集成测试）。
  另：收官后补 condition.md 判例表四组合形式测试时发现 scope `&` 的判例表示
  与实现不符（实现 = 同 group 多 condition，判例写单 condition 内层 atom 组；
  AND 语义等价）——spec 判例已按实现勘正并加展开规则注记。
- **web 前端不引入自动化测试**（2026-08-24 用户裁决，tests/web 空壳目录删除）：
  src/web 约 3700 行无模块 JS 为 spec 明文的薄前端（逻辑住后端、后端已全测）；
  两个月 3 提交的低变更频率 + 零逃逸事故 + 单人短手动回路 + dsh/pika 无浏览器
  测试先例 + uv 单栈不引 node 依赖。**显式触发器**（满足其一重评，届时首选
  纯函数模块化导出 + node 裸断言，仍不引 npm 生态）：①前端逻辑 bug 实际逃逸
  （后端兜不住，如 splitByTopLevel 切坏合法查询）；②单 JS 文件逻辑密度显著
  增长；③前端出现第二作者。
