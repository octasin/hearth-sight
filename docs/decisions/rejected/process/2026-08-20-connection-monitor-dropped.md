# Decision: connection_monitor 连接监控（不作）

Status: rejected — 服务绑定 127.0.0.1 本地使用，PG 断开时页面本身即报错，心跳指示灯无实际收益

## Problem

web 编辑器需要感知后端存活：旧方案 4s 固定轮询。曾规划前端心跳指示灯
（connection_monitor.js 轮询 /api/heartbeat）+ 服务端空闲自关（heartbeat.py
_idle_watcher 超 120s 退出）的双向方案，spec 已写（P2.1 随 78ec7af 吸收进
docs/specs/web/editor/connection_monitor.md），代码从未落地。

## Alternatives considered

**实现双向心跳方案。** 2026-08-02 明确不作：本地回环部署下 PG 断开页面即报错，
心跳灯不增加可感知信息；空闲自关的价值（省常驻进程）抵不过复杂度。原 spec
于 2026-08-20 活文档引用门禁首跑中被发现整篇描述从未存在的代码，删除并落本
记录——"不作"的理由是防重提的全部价值，不再留现在时文档。
