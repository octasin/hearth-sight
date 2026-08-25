# Decision: bg_minions 表格数字列被压断换行——列宽重配 + nowrap 列标志

Status: implemented

## Problem

酒馆随从表格（cards / compare 共用配置）在窗口窄于表格总宽时，星级/攻击/生命列的数值
被拆成两行（用户报"chip 换行"），同时 分类/随从类型/种族池/份数 列宽超出内容实际所需。

## Root cause

两层叠加：

1. **列宽分配失当**：chip 四列（分类 60 / 随从类型 80 / 种族池 80 / 份数 56px）远超内容
   实际（实测 v322 全库 274 行：分类恒 1 chip、随从类型至多 1 chip、种族池至多 2 chip
   且逐行堆叠、份数至多 2 字符），数字三列 48px 偏紧；总宽 hint 1208px 超出常见容器。
2. **auto 表格布局 + `break-word` 的挤压机制**（table_views spec "长文本靠换行不靠加宽"
   的全局 td 规则）：总宽超容器时浏览器按 min-content 挤压各列，长文本列 min-content
   极小（可断词），数字列同样可被 break-word 拆到 1 字符——结果数字列被优先压扁，
   "12" 断成两行。width 只是建议值，挡不住这个机制。

## Fix

- **列宽重配**（bg_minions.toml）：星级/攻击/生命 48→56px + nowrap；chip 三列压缩到
  "一行恰容最宽 chip、多 chip 换行堆叠"（用户裁决换行可接受，2026-08-25）：分类 48 /
  类型（原随从类型短表头）46 / 种族池 50px，配 `td-chip` 类（td/th 同款窄内边距 5px，th 降一档字号——用户识破
  表头 nowrap 下标签文字才是列宽地板）+ 表格内 chip 缩小一档（0.78em /
  padding 1px 5px），cards 与 compare 双端消费。
- **`nowrap = true` 列配置标志**（新字段）：数字列防 auto 布局 + break-word 把
  min-content 压到 1 字符拆断；应用于 bg_minions 星级/攻击/生命/份数/金卡检查。

## Alternatives considered

**仅调列宽**：常见窗口下缓解，但挤压机制仍在——更窄的窗口数字列照样断行。

**全局给短值列自动 nowrap**（按内容长度猜测）：隐式魔法，配置不自文档；显式字段符合
"字段驱动前端分支"的既有原则。

## Consequences

`nowrap` 是通用列字段，其他视图数字列可按需采用（分批接线）。chip 列重配后随从类型/种族池
多 chip 仍逐行堆叠（pre-line 既有设计，非缺陷）。
