# Decision: project 回填第三批（P3）——schema 演进族 + 搜索 UI 族

Status: implemented

## Problem

P2 后余量 135 篇。第三批选与 P2 真值表线程连贯的 schema 演进族
（value/ref_value 拆分、locale_text 迁移）加两篇搜索 UI 设计史
（card_views、排序语法）。

## Decision

四篇裁决（提交 bdc648a / f3312eb / 本提交）：

1. card_tag value/ref_value 拆分（2026-07-22）→ decision 回填 + spec
   card_tag.md「列选择准则」节。增量=消费端准则按语境分野（用户定性：
   瀑布流 [num] 用原始值是设计——pk/r badge 承载 map 归属，数字层保持
   dbf 裸值）；"慢慢切 value"设想演化后作废入 Alternatives
2. locale_text 复合类型迁移（2026-07-12~13）→ decision 回填 +
   pg-pitfalls 两判例（CASCADE 只跟随实库 FK；7-12 torn page 拦截案例
   与 7-25 自愈互补）+ card_locale 废弃 spec 死链修正
3. card_views 设计（2026-08-01）→ spec 设计不变式节。search_like 一手
   理由（用户）：编写态脚手架防 AI 手写语法树出错；服务器零解析面；
   必须删的理由=左值是可变标记名、字符串持久化即死耦合、树是生成时
   解析的去耦合终态。单选 vs 多选一手理由（用户收批后补充）：不希望模式太复杂，单选简单且符合需求（酒馆随从/法术分开视图即可），不做多选——YAGNI
4. 搜索排序语法（2026-08-02）→ spec「排序唯一性与分页保序」节
   （tiebreaker 不变式 + 表格两步保序）

**判例：用户记忆核实是回填的增值面。** ②上桌时用户提示"pg dump 印象
里失败过一次"——核实为 COPY TO/FROM CSV crash（7-25 重建判例已在
pg-pitfalls，时序非迁移当天）；①上桌时的 tag_cards 定性问题引出
"badge 承载归属"的一手设计理由。回填不是誊写，是带着记忆的主人一起
对现状。

## Alternatives considered

**③④立 decision。** 否决——近期（8-01/8-02）、机制在世、无张力，
spec 是技术不变式的家；decision 留给有备选战争的裁决。

**④补可排序性逐类型规则表。** 否决——order_warnings 机制已在场，
逐类型表让代码 `_UNORDERABLE_TYPES` 当唯一权威，spec 转述即第二真相源。

## Consequences

P3 收批后余量 131 篇（project/ 85 + 根散篇 project_* 38 + 无前缀 8）。
三批累计：12 篇回填、2 个生产 bug 修复级发现、pg-pitfalls +4 判例、
spec 增强 8 处。

来源: docs/_import/distill-queue.md P3 各行（完整裁决记录）
