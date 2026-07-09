# backup — 游戏源文件备份

每次版本更新后、其他 step 修改游戏文件之前，把核心源文件复制到 `store/backups/`。纯安全网——产出不被任何下游消费，仅供人工追溯。

## 输入

| 输入项 | 来源 | 说明 |
|--------|------|------|
| `install_path` | `infra/paths/` | 定位游戏安装目录 |
| `dbf.unity3d` | `<install_path>/Data/Win/dbf.unity3d` | 卡牌数据库 |
| `Strings/` | `<install_path>/Strings/` | 全部 locale 文本文件（递归） |
| `Managed/` | `<install_path>/Hearthstone_Data/Managed/` | 游戏全部 .NET DLL，含 `Assembly-CSharp.dll` 及所有引用 |

## 状态文件

`store/backups/.last_backup.toml` — 记录上次备份的版本和文件摘要，用于跳过重复备份。

```toml
version_name = "36.0.0.245258"
backup_hash = "abc123def456"
```

`backup_hash` 为 `md5(dbf.unity3d + Strings/* 全部文件 + Managed/* 全部文件)`。与 `infra/core_hash`（dbf + Strings only）不同——core_hash 判 card data 变更，backup_hash 判备份源变更。

文件不存在 → 视为首次运行，无条件备份。

## 输出

`store/backups/<version_name>_<date>/` — 三个来源的副本：

```
<version_name>_<date>/
├── dbf.unity3d
├── Strings/
│   ├── enUS/
│   │   ├── GLOBAL.txt
│   │   └── ...
│   └── zhCN/
│       └── ...
└── Managed/
    ├── Assembly-CSharp.dll
    ├── Assembly-CSharp-firstpass.dll
    └── ...
```

`<date>` 为 `YYYY-MM-DD`。同一版本同一天重跑管道时，目录已存在则覆盖（last_backup 已通过 hash 判重，不会走到这步；仅手动删状态文件后重跑的场景）。

## 处理流程

### 1. 获取当前版本信息

调用 `infra/product_db/` 获取 `version_name`。

计算 `backup_hash = md5(dbf.unity3d + Strings/* 全部文件 + Managed/* 全部文件)`。文件字节读取逻辑与 `infra/core_hash/` 同模式——递增 `hashlib.md5()`，每个文件分块读 64KB。

任一失败 → fatal。

### 2. 判重

读取 `store/backups/.last_backup.toml`：

- **文件不存在** → 首次运行，执行备份
- **`version_name` 和 `backup_hash` 均匹配** → 已备份，skip（退出码 0，不复制）
- **任一不匹配** → 新版本或源文件有变更，执行备份

### 3. 复制

创建 `store/backups/<version_name>_<date>/`，依次复制三个源：

| 源 | 目标 |
|----|------|
| `<install>/Data/Win/dbf.unity3d` | `<backup>/dbf.unity3d` |
| `<install>/Strings/` | `<backup>/Strings/`（递归复制） |
| `<install>/Hearthstone_Data/Managed/` | `<backup>/Managed/`（递归复制，含全部 DLL） |

任一源缺失 → fatal。复制失败（磁盘满等）→ fatal。

### 4. 更新状态文件

备份成功后，写入 `store/backups/.last_backup.toml`：

```toml
version_name = "<当前版本号>"
backup_hash = "<当前 backup_hash>"
```

## 日志与错误处理

日志写入 `store/logs/assets/backup.log`。fatal 级别弹出 toast 通知。

| 级别 | 场景 |
|------|------|
| **fatal** | product_db 不可用 / backup_hash 计算失败 / 源文件缺失 / 复制失败 |
| **info** | 判重通过跳过 / 备份开始 / 各源复制进度 / 状态文件更新 |

无 error 降级——备份要么完整成功，要么 fatal。不存在 partial 状态。

## 与其他 step 的关系

| step | 关系 |
|------|------|
| `card_image` | **backup 必须在 card_image 之前**——card_image 的 DLL 注入会就地覆盖 `Assembly-CSharp.dll`，先备份才能保留原始 DLL |
| `version` | 无依赖——backup 直接读 `infra/product_db` + 自算 `backup_hash`，不走 PG version 表。`backup_hash` 覆盖范围大于 `core_hash`（多 Managed/），两者独立 |

backup 产出不被任何 step 消费。它是纯安全网。
