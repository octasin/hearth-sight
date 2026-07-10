# product_db — 版本与路径发现

从暴雪 Battle.net Agent 的 `product.db` 中提取炉石传说的安装路径和版本号。这是多个数据资产的基础输入——它们不各自读 product.db，而是依赖此模块提供统一接口。

继承 `InfraModule`（`infra/base/`）。所有失败统一返回 error tuple，由调用方决定 fatal 或 error。

## API

```python
product_db.read_install_path() -> str | ErrorTuple
product_db.read_version_str() -> str | ErrorTuple
product_db.is_error(value) -> bool
product_db.error_message(value) -> str
```

`is_error` / `error_message` 继承自 `InfraModule`。

### `product_db.read_install_path()`

返回炉石安装目录的绝对路径字符串。

```python
from src.infra.product_db import product_db

install_path = product_db.read_install_path()
if product_db.is_error(install_path):
    tracker.fatal(product_db.error_message(install_path))
```

### `product_db.read_version_str()`

返回完整版本号字符串（如 `"36.0.0.245258"`）。

```python
version_str = product_db.read_version_str()
if product_db.is_error(version_str):
    tracker.fatal(product_db.error_message(version_str))
```

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `product.db` | `C:\ProgramData\Battle.net\Agent\product.db` | 暴雪 Agent 产品数据库，固定路径，只读 |

## 输出

| 字段 | 路径 | 示例值 |
|------|------|--------|
| `install_path` | `root.f1` → 找到 `f1 == "hs_beta"` 的条目 → 该条目 `f3.f1` | `D:/game/Hearthstone` |
| `version_str` | 同上 → 该条目 `f4.f1.f7` | `36.0.0.245258` |

## 消费者

| 模块 | 用途 |
|------|------|
| `infra/paths/` | 读取 install_path，作为 `game()` 的第一策略；失败时尝试下一策略 |
| `pipeline/version/` | 读取 version_str，写入 version 表 |
| `pipeline/backup/` | 读取 version_str，记录备份版本标识 |
| `pipeline/full_cs/` | 读取 version_str，判断是否需要重新反编译 |

---

## 文件结构

product.db 是 protobuf wire format 文件，不依赖 `.proto`：

```
root (InstallDB)
  f1 (repeated): product 条目
    f1: product_id    string  — "hs_beta"
    f2: short_name    string  — "hsb"
    f3: install_info  message
      f1: install_path  string
    f4: manifest      message
      f1: version_info  message
        f7:  version_str  string
```

炉石条目通过 `f1 == "hs_beta"` 或 `f2 == "hsb"` 识别。

## 处理流程

### 1. 定位并读取文件

固定路径 `C:\ProgramData\Battle.net\Agent\product.db`。不存在 / 读取失败 → error tuple。

### 2. 遍历产品条目

`root.f1` 是 repeated message。逐个遍历，找到 `f1 == "hs_beta"` 或 `f2 == "hsb"` 的条目。找不到 → error tuple。

### 3. 提取 install_path

在找到的炉石条目内：

```python
walk_one(entry, path=(3, 1))  # 条目内 f3.f1 → install_path
```

decode UTF-8。不存在 → error tuple。

### 4. 提取 version_str

同样在炉石条目内：

```python
walk_one(entry, path=(4, 1, 7))  # 条目内 f4.f1.f7 → version_str
```

decode UTF-8。不存在 → error tuple。

`_find_hs_entry()` 读取 product.db 并遍历 `root.f1` 的 repeated 条目，匹配 `f1 == "hs_beta"` 或 `f2 == "hsb"`。找到后返回该条目的原始 bytes，供 `read_install_path` / `read_version_str` 用 `walk_one()` 按路径提取。

## walk_one() / walk() 实现

`walk(data, path)` 在 protobuf wire format 中按字段编号路径逐层定位，不依赖 `.proto` 文件：

- 字段编号匹配 → 路径结束则返回原始 bytes，否则递归进入子消息
- 字段编号不匹配 → 按 wire type 跳过
  - wire type 0 (varint)：读 varint 跳过
  - wire type 1 (fixed64)：跳过 8 字节
  - wire type 2 (len-delim)：读长度，跳过内容（匹配则进入）
  - wire type 5 (fixed32)：跳过 4 字节

`path=(1,)` 遍历 `root.f1` 的 repeated 条目，对每个条目 yield 其原始 bytes。

## 错误处理

模块不判级、不打 log——所有失败统一返回 error tuple，由调用方决定处理方式。

| 场景 | 行为 |
|------|------|
| product.db 不存在 | error tuple |
| 文件中无 hs_beta/hsb 条目 | error tuple |
| install_path 不存在 | error tuple |
| version_str 不存在 | error tuple |
| 文件损坏 / protobuf 解析失败 | error tuple |

> 旧版 spec 在此处标"fatal"。改为 InfraModule 后，模块本身只返回 error tuple，判级权上移至调用方。对于 `pipeline/version/`，这些错误仍然是 fatal；对于 `infra/paths/`，product_db 失败仅意味着当前策略失效，可尝试下一策略。
