# Decision: card_image finalize 崩溃窗口与 resume 冗余拷贝修复

Status: implemented

## Problem

finalize 原顺序：清空 previous/ → **move** 旧图 current→previous → move staging→current。
中途崩溃后，resume 路径"从 current 拷回已完成批次"扑空——旧版本卡图（游戏更新后**不可重渲染**）
存在真实丢失窗口；且 previous/ 被清空重拷的组合会丢掉崩溃前已保全的旧图副本。
另：resume 分支把整个 current/ 拷进 staging（~6.5G 无谓 IO）——正确性并不需要
（未变更卡的图留原地即可，finalize 从不触碰它们），疑似历史遗留。

## Root cause

finalize 用 move 语义管理唯一副本，把"搬迁"与"交付"耦合在一个不可重入的序列里；
resume 的拷贝逻辑是为 move 语义打的补丁，既救不了中途崩溃又付出全量 IO。

## Fix

finalize 改为崩溃安全四步：①previous/ 按转移标记 `_transition.toml` 重建（同转移重跑
skip-if-exists 保留真旧图副本，新转移清空重拷）；②**copy**（非 move）current→previous；
③staging→current；④已删卡与变更卡未再产出的变体（以本次 finalize 为该卡交付过文件为前提）
移出 current。resume 分支删除全量拷贝。新增两个崩溃语义测试
（同转移重跑保真 previous / 跨转移重建）。

## Alternatives considered

**保留 move，只调换顺序先搬 staging。** previous 需要旧图，staging 覆盖后旧图即失——顺序无解，
必须 copy。

**skip-if-exists 不加转移标记。** 相邻两个版本转移涉及同一卡时，previous 里留着上一转移的
陈旧副本会被误当成"已拷"——需要转移身份区分"同转移重跑"与"新转移"。

**陈旧变体清理不设交付前提。** 同转移重跑且 staging 已空时（全部已搬入 current），会把
已就位的新图误判为陈旧删除——实测撞见后补上 delivered 守卫。

## Consequences

finalize 幂等且 current/ 全程不缺图；代价是增量场景多拷一份变更集（数百文件，秒级）。
不适用范围: 全量导出时 current 残留上一代已删卡陈旧图的存量问题仍在（W3.9d），
本次仅修复增量路径。
