import importlib
from datetime import datetime
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

from src.infra.logging import setup_logger, ErrorTracker, set_pipeline_run_dir, rotate_pipeline_logs

# (name, display_name, dependencies, module_path)
#
# 依赖分两类：
#   数据依赖 — B 真正读取 A 的产出（PG 表 / 文件），漏掉会运行时出错
#   顺序锁   — B 不读 A 的产出，但必须 A 完成后 B 才开始
#
# 顺序锁的典型用途：
#   card_text 是所有 PG 写入中最复杂的一步——如果有前置步骤出错（数据残缺、
#     字段类型异常），文本渲染大概率也会崩。声明依赖所有其他 PG 写入步骤，
#     确保 card_text 是最后一个写 PG 的：前置步骤干净 → 再跑渲染，前置有问题
#     → 尽早暴露，不浪费时间去跑注定失败的复杂渲染
#   card_image 导出卡图需要巨量时间（数千张卡 × 每张数秒）。声明依赖所有
#     步骤，确保它是整个管道的最后一步：不在它后面再接任何东西，前置异常
#     尽早暴露，不浪费数小时去渲染注定要重跑的批次
STEPS = [
    # 无依赖 — 独立运行
    ("backup",           "backup",           [],                                                          "src.pipeline.backup"),
    ("full_cs",          "full_cs",          [],                                                          "src.pipeline.full_cs"),
    ("version",          "version",          [],                                                          "src.pipeline.version"),
    # 数据依赖 version
    ("keyword_text",     "keyword_text",     ["version"],                                                 "src.pipeline.keyword_text"),
    ("card_race",        "card_race",        ["version"],                                                 "src.pipeline.card_race"),
    ("tag_enum",         "tag_enum",         ["version", "full_cs"],                                      "src.pipeline.tag_enum"),
    # 数据依赖 version（读 dbf CARD asset 展开为列）
    ("card_asset_data",  "card_asset_data",  ["version"],                                                 "src.pipeline.card_asset_data"),
    # 数据依赖 version + card_asset_data（FK + 读列）
    ("card_tag",         "card_tag",         ["version", "card_asset_data"],                               "src.pipeline.card_tag"),
    ("tag_stats",        "tag_stats",        ["card_tag"],                                                 "src.pipeline.tag_stats"),
    ("version_stats",    "version_stats",    ["version", "card_asset_data"],                               "src.pipeline.version_stats"),
    ("card_counterpart", "card_counterpart", ["version", "card_asset_data"],                               "src.pipeline.card_counterpart"),
    ("card_related",     "card_related",     ["version", "card_asset_data"],                               "src.pipeline.card_related"),
    # card_text: card_asset_data/card_tag 数据依赖 + card_counterpart/card_related 顺序锁（PG 写屏障）
    ("card_text",        "card_text",        ["version", "card_asset_data", "card_tag",
                                              "card_counterpart", "card_related"],                         "src.pipeline.card_text"),
    # card_snapshot: 数据依赖 card_asset_data/card_tag/card_text（三表全量快照，排在 card_text 之后）
    ("card_snapshot",    "card_snapshot",    ["version", "card_asset_data", "card_tag",
                                              "card_text"],                                               "src.pipeline.card_snapshot"),
    # card_asset_registry: version 数据依赖（读 CARD asset 做字段映射，不依赖其他管道输出）
    ("card_asset_registry",    "card_asset_registry",    ["version"],                                                  "src.pipeline.card_asset_registry"),
    # tag_registry: card_asset_data/card_tag 数据依赖 + full_cs/card_text/tag_enum 顺序锁
    ("tag_registry",     "tag_registry",     ["version", "card_asset_data", "card_tag",
                                              "full_cs", "card_text", "tag_enum"],                        "src.pipeline.tag_registry"),
    # set_registry: version 数据依赖 + full_cs/card_text 顺序锁
    ("set_registry",     "set_registry",     ["version", "full_cs"],                                         "src.pipeline.set_registry"),
    # card_image: backup/version/card_asset_data/card_tag/card_text/card_snapshot 数据依赖 + tag_registry/set_registry 顺序锁（末端锚点）
    ("card_image",       "card_image",       ["backup", "version", "card_asset_data", "card_tag",
                                              "card_text", "card_snapshot", "tag_registry",
                                              "set_registry"],                                             "src.pipeline.card_image"),
]


def run():
    run_dir = Path("logs/pipeline") / datetime.now().strftime("%Y-%m-%d_%H-%M")
    set_pipeline_run_dir(run_dir)
    logger = setup_logger("pipeline")
    tracker = ErrorTracker(logger)
    tracker.info("Pipeline started")

    step_map = {name: (display, deps, path) for name, display, deps, path in STEPS}
    order = _topological_order(step_map)

    results = []
    try:
        for name in order:
            display, _, module_path = step_map[name]

            if module_path is None:
                tracker.info(f"[{display}] skipped — not implemented")
                results.append((name, "not_implemented"))
                continue

            tracker.info(f"[{display}] running...")
            status = _run_step(name, module_path, tracker)
            results.append((name, status))
            if status in ("fatal", "exception"):
                tracker.error(f"Pipeline halted — {display} 失败，后续步骤跳过")
                break
    finally:
        _report(results, tracker)
        rotate_pipeline_logs(max_keep=5)
        tracker.summary_and_exit()


def _topological_order(step_map):
    """Return step names in dependency order using graphlib.TopologicalSorter."""
    graph: dict[str, set[str]] = {name: set(deps) for name, (_, deps, _) in step_map.items()}
    ts = TopologicalSorter(graph)
    try:
        return list(ts.static_order())
    except CycleError as e:
        raise RuntimeError(f"Circular dependency detected: {e}") from e


def _run_step(name, module_path, tracker):
    try:
        mod = importlib.import_module(module_path)
        mod.run()
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 1
        if code == 0:
            tracker.info(f"[{name}] completed")
            return "completed"
        elif code == 2:
            tracker.info(f"[{name}] completed with errors")
            return "completed_with_errors"
        else:
            tracker.error(f"[{name}] FATAL — pipeline stopped")
            return "fatal"
    except Exception as e:
        tracker.error(f"[{name}] exception: {e}")
        return "exception"

    tracker.info(f"[{name}] completed")
    return "completed"


def _report(results, tracker):
    tracker.info("=" * 48)
    tracker.info("Pipeline summary:")
    for name, status in results:
        label = {
            "completed": "OK",
            "completed_with_errors": "OK (errors)",
            "not_implemented": "SKIP (not implemented)",
            "fatal": "FATAL",
            "exception": "EXCEPTION",
        }.get(status, status)
        tracker.info(f"  {name:20s} {label}")

    fatal = any(s in ("fatal", "exception") for _, s in results)
    if fatal:
        tracker.error("Pipeline stopped due to fatal error — fix and re-run")


if __name__ == "__main__":
    run()
