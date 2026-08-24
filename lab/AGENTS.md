# lab/ — 实验区

实验 = 带生命周期的记录单元。结构由 `scripts/verify_repo.py` 强制。

## 目录结构

```
lab/
├── AGENTS.md                     # 本文件
├── YYYY-MM-DD-<topic>/           # 活跃实验：名字必须带日期前缀
│   ├── NOTES.md                  # 必须存在：目的 / 假设 / 过程 / 结论 / 去留决定
│   ├── scripts/                  # 实验代码，自含
│   └── output/                   # 实验私有产出，不共享（禁止写到 lab 根或项目其他区域）
└── archived/                     # 冻结压缩包（YYYY-MM-DD-<topic>.zip）：
                                  #   归档一律用 `scripts/archive_lab.py`
                                  #   （打包→校验→删源一个动作，勿手敲压缩命令）；
                                  #   包内容不进校验，扩展名↔魔数一致性进 verify_repo
```

## 生命周期：默认删除，保留是例外

每个实验结束必须三选一，决定写进 NOTES.md 最后一节：

- **promote** — 结论提进 `docs/notes/`（外部发现）或 `docs/decisions/`（取舍）；
  代码值得留 → `scripts/`（独立工具）或 `src/`（被管线/服务引用）。**然后删除实验目录**。
- **archive** — 确有复看价值 → `uv run python scripts/archive_lab.py <实验目录>`（校验不过自动保源）；
- **discard** — 直接删除。

## 依赖与环境（三层，不配就是对的）

1. 默认：`uv run`，直接用主项目环境——大多数实验只需要已有依赖。
2. 额外包：脚本头部 PEP 723 内联声明，`uv run script.py` 自动装、随实验销毁：

   ```python
   # /// script
   # dependencies = ["lark"]
   # ///
   ```

3. 长期隔离：实验目录内独立 `pyproject.toml`，随实验目录一起删/归档，永不外泄。

## 规则

- `lab/` 根下只允许带日期前缀的实验目录、`archived/`、本文件——禁止散文件。
- 产出与垃圾都留在实验目录内，实验关闭时一并消失。
- 游戏目录写入类实验（注入/渲染）注意：副作用在游戏安装目录的，恢复方法写进 NOTES.md。
