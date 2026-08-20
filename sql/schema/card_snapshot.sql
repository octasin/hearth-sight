-- mirror: 对账基准，勿直接执行

-- 分区父表：子表 *_vNNN 不入镜像

-- 语义见 docs/specs/schema/pg/card_snapshot.md（为什么/读写方）

CREATE TABLE card_snapshot (
    version_id integer NOT NULL,
    m_id       integer NOT NULL,
    data       jsonb NOT NULL,
    PRIMARY KEY (version_id, m_id)
);
