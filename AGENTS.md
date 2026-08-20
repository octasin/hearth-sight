# hearth-sight — 炉石卡查

游戏版本更新后从本地游戏文件提取卡牌数据 → PG 存档 → FastAPI 后端 → 网页展示/搜索/diff/标注。

## 进入项目先看

| 场景 | 先读 |
|---|---|
| 任何工作开始 | `TODO.md` — 工作面板（**生成视图，勿手改**）：任务与开放问题一屏概览，详情下钻 `todo/` 卡片 |
| 写任何文档/记录前 | `docs/AGENTS.md` — docs 树权限矩阵（什么写在哪、何时写、谁校验） |
| 记决策/踩坑前 | `docs/decisions/README.md` — 记录骨架与规则 |
| 做实验前 | `lab/AGENTS.md` — 实验协议 |
| 迁移期（P0–P5 未完成前） | `docs/_import/migration-plan-v1.md` — 迁移计划、工作流与开放问题 |

## 区域地图

| 区域 | 内容 | 版本控制 |
|---|---|---|
| `src/` `tests/` | 生产代码（管线 + 服务端 + web 静态页） | git |
| `sql/` | 数据库侧定义：schema/ 镜像 DDL（对账基准，勿执行）+ functions/ 部署源（幂等） | git |
| `tools/` | C# 管线工具链（enum_extractor / injector / alphatool） | git（bin/ 除外） |
| `scripts/` | 仓库维护 Python（verify_* 校验、对账） | git |
| `config/` | 三写者活数据（管线再生成 + Web 编辑 + 人工标注） | git |
| `run/` | 启动器 cmd | git |
| `todo/` | 工作卡片区（一卡一文件，完成即删；`TODO.md` 为其生成视图） | git |
| `docs/` | 记忆系统单树（specs/notes/decisions/game/tools） | git（game/tools/_import 除外） |
| `lab/` | 实验区（默认删除） | 不进 git（仅 AGENTS.md） |
| `artifacts/` | 可再生产物 + 版本归档卡图 | 不进 git |
| `logs/` | 运行日志与证据（版本目录寻址，卫生门禁管根散文件） | 不进 git |
| `tmp_output/` | 显性临时区（每次覆盖写，零保留价值；与 artifacts/ 边界 = 保留价值，非可再生性） | 不进 git |
| `backups/` | 游戏版本快照（唯一原始档案） | 不进 git |

## 写入纪律（摘要，细则见 docs/AGENTS.md）

- 非平凡变更（行为/契约/结构/流程）→ **同一提交**新增或更新一条 `docs/decisions/` 记录
- agent 产物先进隔离区（`lab/`、`docs/_import/`），经显式决定提升，不直写生产区
- 汇报只列**实际跑过的命令与结果**，不转述未亲验的基线/状态；引用历史结论须注明出处
  （decision/commit）——dsh "report only commands run"
- 调查/考古类结论（反编译/逆向/行为推断）按**证据分级**入账：L1 代码实证（文件:行）、
  L2 数据实证（查询与数字）、L3 叙事/推断——L3 未过反例检验不得进结论区，提不出反例
  标"未经对抗审查"（pika solver/verifier 分离背书，判例 2026-08-21 标记语义考古，
  decisions/implemented/process/2026-08-21-evidence-grading-discipline.md）
- 提交前跑 `python scripts/verify_repo.py`

## 技术栈

- Python ≥3.14（uv 管理；入口 `run/*.cmd` → `src/run/*`，无 entry points）
- PostgreSQL 18（`D:\app\postgresql`，库名 hearthstone；本地连接 trust 免密，pg_config.toml 无密码）
- 游戏安装路径经 Battle.net product.db 解析（`src/infra/paths.py`）
- 服务：`uv run uvicorn src.server.main:app --port 8000`（回环 + X-API-Key 鉴权）
- 测试：`uv run pytest`（基线：1249 passed 全绿，2026-08-20；W3 余项 1206→1237，
  引用完整性两级门禁 +12）
- C# 工具链：`dotnet build`（tools/，详见其 AGENTS.md）；`ilspycmd`（full_cs 反编译）
