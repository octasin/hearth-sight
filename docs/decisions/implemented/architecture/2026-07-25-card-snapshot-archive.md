# Decision: card_snapshot 自包含档案——JSONB、无 FK、纯 SQL 可恢复

Status: implemented

## Problem

card_raw 时代终结后（7-25 删除），四张源表（card_asset_data / card_set /
card_tag / card_text）需要一个互为备份的档案：本机蓝屏频发（后续 8-21
四起 DataCorrupted 证实该风险真实），坏分区需要能从备份重建。

## Decision

**card_snapshot = 每版本每卡一行 JSONB 全量档案**（`(version_id, m_id,
data JSONB)`，PARTITION BY LIST，320+ 分区，5.15M 行）。data 四段：
card（asset 全字段，JSONB 天然容差 dbf 29 字段 vs XML 11 字段）、tags
（主值 map，pk/r/ref_value 不存、恢复时默认 false/null）、text（四渲染
× 14 locale）、set_id。

**JSONB，否决 BYTEA + MessagePack + zstd。** 决定性约束：**恢复时 PG
必须能自己解压**——BYTEA 路线需要 Python 中介（解压→吐回 PG），JSONB
支持 `data->'card'`、`jsonb_each(data->'tags')` 纯 SQL 恢复。PG 内置
LZ4 TOAST 压缩抵消 key 名冗余；磁盘代价 ~15-25GB，用户接受——买的是
灾难日的独立作战能力。

**无 FK 是必要条件而非疏漏。** 备份表故意与源表解耦：源表损坏时 FK
反而阻止恢复（无法 INSERT 引用不存在的行）；恢复本身就是"源表不完整
→ 从备份补全"的过程。判例（2026-07-25 用户纠错）：agent 曾把
card_snapshot 列入"需要连带删除"的表名单——它是独立档案，源表被删
它也不受影响。

**读禁令**（存在理由，另见 schema/pg/card_snapshot.md）：仅恢复管线
可访问——备份要最小化蓝屏伤害面，读也产生页面写，写不落在唯一备份上。

## Alternatives considered

**BYTEA + MessagePack + zstd。** 压缩率更高，但恢复需 Python 中介，
违反"PG 自解压"约束。

**与源表建 FK 保一致性。** 与恢复场景直接冲突（见 Decision）。

**依赖源表互备（无独立档案）。** 单表损坏无独立恢复源。

## Consequences

实战战绩（7-25）：card_tag_v275、card_text_v271 坏分区经逐版本对比
恢复；v319 set_id 从 backups dbf 修复（旧 rebuild 脚本漏读
CARD_SET_TIMING；m_cardId 是整数 m_id 而非字符串）。Round-trip 验证
三表全匹配；register_composite 踩坑入 pg-pitfalls。recover 入口
run/recover.cmd + src/pipeline/backup/。

来源: _import/claude-memory/project/project_card_raw_self_contained_archive.md
（2026-08-22 回填，P4-④①）
