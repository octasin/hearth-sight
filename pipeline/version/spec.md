# version — 版本发现

每次管道运行时，从暴雪 Agent 的 product.db 读取当前游戏版本信息，写入 PG `version` 表。这是所有下游管道的锚点——card_raw、card_text、card_image 等都通过 `version.id` 定位当前版本数据。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `version_str` | `infra/product_db/` | 完整版本号字符串 |
| `core_hash` | `infra/core_hash/` | `md5(dbf.unity3d + Strings/* 全部文件)`，文件原始字节由 core_hash 模块内部读取 |

> version 管道本身不再直接访问文件系统——路径定位和文件读取由 `infra/core_hash/` 封装。

## 输出 — version 表

```sql
CREATE TABLE version (
    id              SERIAL PRIMARY KEY,
    version_name    TEXT NOT NULL,
    core_hash       TEXT NOT NULL,
    extracted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (version_name, core_hash)
);
```

| 字段 | 来源 | 说明 |
|------|------|------|
| `id` | 自增 | 内部主键，被 card_raw / card_tag / card_text 等通过 FK 引用。仅 PG 内部使用，不暴露给 TOML 等外部消费者 |
| `version_name` | product.db → f4.f1.f7 | 完整版本号字符串，如 `36.0.0.245258`。不拆段，不解析 |
| `core_hash` | 自算 | `md5(dbf.unity3d + Strings/* 全部文件)`。与 `version_name` 联合判重 |
| `extracted_at` | `NOW()` | 管道执行时间 |

---

## 处理流程

### 1. 获取版本信息

调用 `infra/product_db/` 获取 `version_str`。

失败 → fatal（由 infra 层返回哨兵，调用方判级）

### 2. 计算 core_hash

调用 `infra/core_hash/` 的 `compute()`，获取 `md5(dbf.unity3d + Strings/* 全部文件)` 的 hex 摘要。

失败 → fatal（dbf 或 Strings 缺失，core_hash 模块返回 error tuple）

### 3. 判重

查询：

```sql
SELECT id FROM version
WHERE version_name = %s AND core_hash = %s
```

- **已存在** → 直接返回已有 `id`，不重复插入
- **不存在** → 插入新行

没有 UPDATE。相同的 `(version_name, core_hash)` 总是同一行。`version_name` 相同但 `core_hash` 不同（暴雪暗改）→ 插入新行。

### 4. 写入

```sql
INSERT INTO version (version_name, core_hash) VALUES (%s, %s) RETURNING id;
```

返回 `id` 供下游使用。

---

## 日志与错误处理

| 级别 | 场景 |
|------|------|
| **fatal** | product.db 不存在 / 无 hsb 条目 / f3.f1 缺失 / f4.f1.f7 缺失 / core_hash 计算失败 |
| **error** | 无（本管道不产生 error 降级） |

只有 fatal 和正常完成两种结果。不存在 partial 状态——version 行的写入是单条 INSERT，要么成功要么失败。

---

## 与其他 asset 的关系

| 下游 asset | 使用方式 |
|------------|---------|
| `card_raw` | 读 `install_path` 定位 dbf，读 `version.id` 写 FK |
| `card_text` | 读 `version.id` 定位当前数据 |
| `card_image` | 同 |
| `tag_registry` | 读 `version_name` 写入 tag_registry.toml metadata |
| `set_registry` | 同 |
| `build` | 读最新 `version.id` 导出 JSON |

version 管道本身不感知下游——它只负责发现版本并写入 version 行。下游管道各自验证 version 行存在后再执行。
