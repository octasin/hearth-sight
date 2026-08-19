# IMBUE_SUB_COUNTER (4168)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储 Nature Imbue 计数器的当前值。当 Hamuul Runetotem 的效果激活（`HAMUUL_ACTIVE` 为真）时，`HamuulImbueCounter` 组件读取此 tag 的值，将其显示在英雄技能卡上作为 Imbue 次数文本。

具体流程：`HamuulImbueCounter.Update()` 每帧运行，在确认 controller 有 `HAMUUL_ACTIVE` 后，读取 `IMBUE_SUB_COUNTER` 的值，以 `tag.ToString()` 的形式填入格式化字符串 `GAMEPLAY_HERO_POWER_NATURE_IMBUE`（如 "Nature Imbue (3)"）。

写入方未在客户端代码中。推测此 tag 的值由服务端维护，每当英雄技能被 Imbue 效果触发时递增。

## 代码引用

### HamuulImbueCounter.cs — `Update()`（行：34-39）

```csharp
int tag = controller.GetTag(GAME_TAG.IMBUE_SUB_COUNTER);
this.m_natureImbueText.gameObject.SetActive(true);
this.m_natureImbueText.Text = GameStrings.Format("GAMEPLAY_HERO_POWER_NATURE_IMBUE", new object[]
{
	tag.ToString()
});
```

在通过 `HAMUUL_ACTIVE` 检查后（前置代码第 26 行），读取 controller 的 `IMBUE_SUB_COUNTER` 值，激活计数器文本对象并将数字填入格式化字符串。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAMUUL_ACTIVE | 4167 | 前置条件——`HamuulImbueCounter` 先检查 `HAMUUL_ACTIVE`，为真时才读取此 tag 显示计数器 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | Imbue 次数为 0（计数器可能不显示或显示 0） |
| N | Nature Imbue 已触发 N 次 |

值为非负整数，由服务端递增。具体上限未在客户端代码中暴露。

## dbf

无 dbf 记录——纯运行时 tag，值由服务端在对局中动态更新。
