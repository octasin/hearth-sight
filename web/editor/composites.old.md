# card_schema 编辑器

card_schema.toml 的 Web 编辑器。字段定义列表 + 详情编辑，含链式 source 构建器、guard 编辑、瀑布流预览。

## 页面结构

两个 HTML 页面，共用同一 FastAPI 服务（`/web/` 静态文件 + `/api/schema/` 端点）。

| 页面 | 路由 | 说明 |
|------|------|------|
| `card_schema_list.html` | `/web/card_schema_list.html` | 字段列表表格，增删改入口 |
| `card_schema_editor.html` | `/web/card_schema_editor.html?col=xxx` | 单字段编辑器 |

## 列表页

表格列：PG 列名 | 显示名 | 类型 | 数据来源

- **点击行** → 打开编辑器（`?col=xxx`）
- **hover ×** → 弹出确认后删除
- **"+ 新增字段"** → 弹 prompt 输入 PG 列名 → 打开编辑器（`?col=xxx&new=1`）
- 数据来源列展示简化的 source 描述（tag 名称 + ID、special 名称、boolean sources 的 AND/OR 结构、fills 的逗号列表）

## 编辑器页

### 布局

```
┌─ Topbar ────────────────────────────────────────────────────┐
├─ back-bar: ← 字段列表 | 显示名 · col │ 保存指示器 ──────────┤
├─ scope-bar: 适用范围: N 张卡 | 描述 ─────────────────────────┤
├─ 左面板(340px) ────────┬── 卡牌瀑布流 ──────────────────────┤
│ ┌ 基本信息 ───────────┐│                                    │
│ │ 列名  · 显示名       ││  ┌──┐ ┌──┐ ┌──┐ ┌──┐ ┌──┐       │
│ │ 类型  · enum_ref     ││  └──┘ └──┘ └──┘ └──┘ └──┘       │
│ │ 描述                 ││                                    │
│ └─────────────────────┘│                                    │
│ ┌ guard ────────点击→┐││                                    │
│ │ 摘要一行             │││                                    │
│ └────────────────────┘││                                    │
│ ┌ 数据来源 ────点击→ ┐││                                    │
│ │ 摘要一行             │││                                    │
│ └────────────────────┘││                                    │
│ [删除字段]              ││                                    │
└────────────────────────┴────────────────────────────────────┘
```

### 基本信息卡

| 字段 | 控件 | 说明 |
|------|------|------|
| 列名 | 只读文本 | 创建后不可改 |
| 显示名 (label) | text input | 自由填写 |
| 类型 (type) | select: number/boolean/enum/enum_set/id_set/label_set/string/locale/id | 切换时联动显示/隐藏 enum_ref |
| enum_ref | text input | `type="enum_set"` 且非 special 时显示 |
| 描述 | text input | 自由填写 |

### guard / 数据来源 摘要卡

收起时显示一行摘要：
- guard: `英雄关联牌 [362] <- 酒馆战棋可选 [251]`
- tag: `法力值消耗 [48] 默认=0`
- special: `特殊: class`
- sources: `酒馆随从池 & 酒馆英雄池 & 酒馆法术池`
- fills: `酒馆·禁用种族1 [2703], 酒馆·禁用种族2 [3131], ...`
- card: `card: card_raw.name`

点击 → 左侧滑出 640px 编辑面板。

### 滑出编辑面板

640px 宽，从左侧滑入覆盖在瀑布流上方，半透明遮罩。点 `← 返回` 或遮罩关闭，关闭时自动保存。

#### 数据来源编辑

根据 source 类型展示不同内容：

**未初始化**：显示来源类型选择按钮（tag / card / special / sources / fills）。sources 仅在 `type="boolean"` 时出现，fills 仅在 `type="enum_set"` 时出现。

**tag**：单个 chain entry（L-box 链构建器 + R-box）。

**card**：文本输入框，填写 card_raw 列名。

**special**：文本输入框，填写 special 值（class / keyword / race / set / standard / wild）。

**sources**：OR of AND groups。每个 group 含标题（"AND 组 N"）+ 删除组按钮 + N 个 chain entry + 添加条件按钮。组间 OR 分隔线，底部 "+ 新增 OR 组"。

**fills**：扁平列表。每个入口一个 chain entry（无 AND 分组），底部 "+ 添加入口"。

#### guard 编辑

与 sources 相同结构（OR of AND groups），无数据来源类型选择。

### 链构建器 (L-box)

每个 chain entry 由 L-box + R-box 组成。

**L-box** 包含 hop chip 序列 + 箭头按钮 + 输入框：

```
┌ tag 英雄关联牌 [362] ┐ ← ┌ tag 酒馆战棋 [251] ┐ [搜下一个...  ▾]
                       ↑ 点击翻转方向
```

- **chip**：来源标签 (tag/card) + 名称 + ID，`flex-shrink: 0`
- **箭头**：圆形按钮，`→` 默认正向，`←` 反向（蓝色）。点击翻转
- **输入框**：前缀搜索 autocomplete，候选来自 `/api/schema/sources/search`。`card_id` 类型候选蓝色高亮提示"选中后继续链"
- **选中后**：chip 追加到末尾，默认插入 `→` 方向箭头
- **card_id 选中**：链继续，输入框保持活跃
- **非 card_id 选中**：链完成，R-box 激活，输入框消失
- **删除 (×)**：删末尾 hop，连带其前导箭头一起删。链完成后点 × → 撤销最后一跳回到编辑态

**via 链示例**：

单跳正向：`英雄技能 [362] → 费用 [48]`
单跳反向：`英雄关联牌 [362] ← 酒馆战棋 [251]`
多跳：`英雄技能 [362] → 相关卡牌 [380] → 费用 [48]`

### R-box

按终点 tag 类型自适应：

| 终点类型 | R-box 内容 | 示例 |
|---------|-----------|------|
| boolean | `= TRUE ▾` | 两个选项：= TRUE / = FALSE |
| number | `[>= ▾] [0___] NOT` | 运算符下拉 (>=, >, =, <, <=, IN) + 数值输入 + NOT 切换 |
| enum | `[IN ▾] [值...___] NOT` | 运算符固定 IN + 值输入 + NOT 切换 |
| bitfield | `[HAS ▾] [bit..___] NOT` | 运算符固定 HAS + 值输入 + NOT 切换 |
| string | `[= ▾] [值...___] NOT` | 运算符 (=, IN) + 值输入 + NOT 切换 |
| card_id | 无 R-box | 链继续，输入框活跃 |
| fill entry | `[名字覆盖...___]` | 仅名字覆盖输入框（可选），不写则用 tag 默认名 |

NOT 按钮点击切换，激活时红底白字。

### 保存策略

- **手动保存**：Ctrl+S 快捷键
- **自动保存**：关闭滑出面板时自动触发
- **离开提示**：beforeunload 时若有未保存变更则触发保存
- **状态指示器**：绿点·就绪 / 橙点·未保存

## API

### 端点

| 方法 | 路由 | 说明 |
|------|------|------|
| GET | `/api/schema` | 列出全部字段定义 |
| GET | `/api/schema/{col}` | 获取单字段 |
| PUT | `/api/schema/{col}` | 创建或更新字段（upsert） |
| DELETE | `/api/schema/{col}` | 删除字段 |
| GET | `/api/schema/sources/search?q=` | 搜索 tag/card 来源（autocomplete） |

### GET /api/schema 响应

```json
{
  "fields": [{
    "col": "cost",
    "label": "费用",
    "type": "number",
    "aliases": ["费用", "COST"],
    "description": "法力值消耗",
    "enum_ref": "",
    "source": {
      "kind": "tag",
      "entries": [{
        "hops": [{"name": "法力值消耗", "id": 48, "src": "tag"}],
        "r": {"default": 0}
      }]
    },
    "guard": null
  }],
  "total": 1,
  "metadata": {},
  "tag_types": {"48": "number"}
}
```

### PUT /api/schema/{col} 请求体

```json
{
  "label": "费用",
  "type": "number",
  "aliases": ["费用", "COST"],
  "description": "法力值消耗",
  "source": {
    "kind": "tag",
    "entries": [{
      "hops": [{"name": "法力值消耗", "id": 48, "src": "tag"}],
      "r": {"default": 0}
    }]
  },
  "guard": null
}
```

source 结构：
- `kind: "tag"` → `entries` 数组（1 个 entry）
- `kind: "card"` → `val` 字符串
- `kind: "special"` → `val` 字符串
- `kind: "sources"` → `groups` 二维数组（OR of AND groups）
- `kind: "fills"` → `entries` 一维数组（扁平 fill 列表）

每个 entry 含 `hops`（tag 链，对象和方向字符串混合数组）和 `r`（右值条件）。

### GET /api/schema/sources/search 响应

```json
{
  "results": [
    {
      "src": "tag",
      "id": 48,
      "name": "法力值消耗",
      "type": "number",
      "enum_ref": null,
      "game_tag_name": "COST"
    },
    {
      "src": "card",
      "id": null,
      "card_field": "m_textInHand",
      "name": "描述",
      "type": "locale_text",
      "enum_ref": null
    }
  ]
}
```

来源合并 tag_registry.toml + card_asset_registry.toml，按 name/aliases/game_tag_name/field_name 模糊匹配。

## 校验规则（保存时）

1. source / sources / special 必须恰好提供一个（kind 必须为 tag/card/special/sources/fills 之一）
2. `type="enum_set"` 且 non-special → 必须提供 `enum_ref`
3. `enum_ref` 必须在 tag_registry metadata 中存在（以 `s_` 开头的 variant 名）
4. 所有 source/guard entry 中引用的 tag ID 必须在 tag_registry 中存在
5. fills 下所有 entry 的 tag `enum_ref` 必须与字段 `enum_ref` 一致
6. PG 列名必须匹配 `[a-zA-Z_][a-zA-Z0-9_]*`

校验失败 → 400，返回错误信息数组。

## 卡牌瀑布流

当前为占位（"连接数据库后可展示受影响卡牌"）。后续接入 PG 后按 guard 条件查询受影响卡牌，渲染 card_grid 瀑布流。

## 与其它编辑器的关系

- card_schema 编辑器引用 tag_registry.toml 获取 tag 的类型/名称/enum_ref/bool_kind，但不修改它
- card_schema 编辑器引用 card_asset_registry.toml 获取 card_raw 列定义，但不修改它
- lock.toml 暂不生成，tag 类型决策直接来自 tag_registry。lock 同步工作流延后实现
