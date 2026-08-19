# PROGRESSBAR_TEXT (1773)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 0 条记录
> **三无 tag** — 无代码、无 dbf、无字符串

## 机制

从名称推断，此 tag 用于存储进度条弹窗显示的文本。与同组的 PROGRESSBAR_SHOW (1772)、PROGRESSBAR_PROGRESS (1770)、PROGRESSBAR_CARDID (1771) 一样，推测由服务端在对局中写入，客户端在进度条弹窗显示时读取文本内容。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：155）

```csharp
PROGRESSBAR_TEXT,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROGRESSBAR_SHOW | 1772 | 触发进度条弹窗显示的布尔开关 |
| PROGRESSBAR_PROGRESS | 1770 | 提供当前进度数值 |
| PROGRESSBAR_TOTAL | 1711 | 提供总量数值 |
| PROGRESSBAR_CARDID | 1771 | 提供关联卡牌 ID |

这些 tag 在 GAME_TAG.cs 中枚举相邻（行 149-155），共同服务于 `PopUpProgressBar` UI 组件。
