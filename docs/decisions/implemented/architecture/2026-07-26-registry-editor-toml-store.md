# Decision: registry 编辑器三定案——全量替换、save/touch 分化、管线不用 TomlStore

Status: implemented

## Problem

`config/` 注册表是三写者活数据（管线全量重建 / Web 编辑器 / 人工标注）。
编辑器接入 infra 单例时（2026-07-26）需要裁决三件事：别名列表的写入
语义拆不拆、基类的写模式有几种、管线要不要复用同一基类。

## Decision

**`set_aliases` 全量替换语义，不拆 add/remove。** 与 PATCH API 模型天然
对齐——前端 chip 输入逐个操作但提交前收集为终态列表，后端一个调用
搞定。配两阶段写入：先全量只读校验（`_index.get()`），全部通过后再
写入——中间冲突不产生部分污染索引。

**`TomlStore.save()` / `touch()` 分化为两种写模式。** `save()` 立即
原子写（不检查 dirty）；`touch()` 只标记 dirty 不写盘，配合防抖定时器
（编辑 2 秒后统一 `save()`）。对应编辑器的两种写时机：字段变更防抖
自动保存、点"返回列表"立刻保存。

**管线不用任何 TomlStore 子类。** 管线是全量重建，懒加载缓存与原子
写回对它没有收益——继续 `tomllib` / `tomli_w` 直读直写，`.old.toml`
备份保留在 step7_write，不进基类。

三个注册表编辑器（tag / card_asset / composites）由此统一为
TomlStore 单例 + `save()` 模式；`check_name` / `check_aliases` 前置
给 409 友好错误，`set_name` / `set_aliases` 内部抛 `ValueError` 兜底。

## Alternatives considered

**`set_aliases` 拆分 add/remove 两个操作。** 三重成本：两次 PATCH 间的
并发 race；前端要额外追踪增/删中间状态；后端维护两个更细粒度的 index
操作，逻辑不比全量替换简单。

**`save()` 保留 dirty 检查（单写模式）。** 无法区分两种写时机——立即
写场景调用方被迫先置 dirty（`reg.dirty = True; reg.save()` 模式），
语义绕；防抖场景需要的是显式 touch。分化后两种场景各得一词。

**管线复用 TomlStore（曾尝试）。** 导入单例仅为取 `_path`，全量重建
拿不到懒加载/原子写收益——用户指出后完全还原。

## Consequences

写路径表（立即/防抖）入 specs/web/infra/toml_store/spec.md；管线边界
（不用本基类）同 spec 成文。服务层 `src/server/` 内深层相对引用同步
全改绝对引用（用户强偏好，不深层路径穿越）。

来源: _import/claude-memory/project/project_tag_registry_set_aliases_rollback.md
（2026-08-22 回填，P2-④；现状核对=在世：四件套在 src/server/infra/、
三份 spec 在场；改名/搬迁/import 清单/测试数字等 git 史实不吸）
