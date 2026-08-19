# base — infra 模块基类

所有 infra 模块继承 `InfraModule`，获得独立哨兵 + 错误判定 + 错误消息提取。每个模块导出一个小写单例：`from src.infra.dbf import dbf`。

## API

```python
class InfraModule:
    _error: object         # 实例级独立哨兵

    def is_error(self, value) -> bool: ...
    def error_message(self, value) -> str: ...
    def _err(self, msg: str): ...        # 快捷构造 (self._error, msg)
    def _bubble(self, value, other): ... # 跨模块错误转哨兵
```

### `is_error(value)`

判断 value 是否为当前模块实例的哨兵错误——即 `tuple` 且首元素 `is self._error`。

### `error_message(value)`

返回哨兵错误的消息字符串。若非 error 值则抛出 `TypeError`。

### `_err(msg)`

内部快捷方法，等价于 `(self._error, msg)`。

### `_bubble(value, other)`

把 `other` 模块的错误转成自己的哨兵，非错误值原样返回。消除跨模块调用时的手动 `is_error` + `error_message` + `_err` 三板斧。

## 子类模式

每个 infra 模块定义一个继承 `InfraModule` 的类，模块末尾导出小写单例。调用方通过 `is_error()` / `error_message()` 检查返回值，跨模块调用时用 `_bubble()` 一步完成检查 + 哨兵重包装。

## 不使用 InfraModule 的情况

`infra/pg/` 刻意**不继承** `InfraModule`，使用异常（`RuntimeError`）而非哨兵元组。原因：

- PG 操作是 OS 级进程管理（启停 pg_ctl、Windows 服务），不适合"数据或错误"的二元返回——`ensure_running()` 返回 `None`，`connect()` 返回连接对象
- PG 失败几乎都是 fatal 级别，调用方没有降级空间
- 失败时需要完整异常栈辅助排查

两种错误传递机制在 infra 层并存是刻意设计，不是疏忽。

## 消费者

除 `infra/pg/` 外，所有 infra 模块均继承 `InfraModule`。
