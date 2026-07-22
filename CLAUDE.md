# specs/ — 按管线组织的设计文档

## 目录结构

```
specs/
├── CLAUDE.md                  # 本文件
│
├── pipeline/                  # 管线 — 每个 step 是一个独立的完整 spec
│   ├── main.md                #   编排器（按依赖顺序调度所有 step）
│   ├── backup/                #   游戏文件快照存档
│   ├── full_cs/               #   全量 C# 反编译（每次覆盖，供工具和 AI 读取）
│   ├── version/               #   版本发现（product.db → version 表）
│   ├── keyword_text/          #   dbf KEYWORD_TEXT → keyword_text 表
│   ├── card_race/             #   dbf CARD_RACE → card_race 表
│   ├── tag_enum/              #   C# 枚举 → tag_enum 表（枚举值翻译）
│   ├── card_raw/              #   dbf CARD → card_raw 表（JSONB 归档）
│   ├── card_asset_data/       #   card_raw → card_asset_data 表（展开列 + locale_text + CARD_SET_TIMING）
│   ├── card_tag/              #   dbf CARD_TAG → card_tag 表
│   ├── card_counterpart/      #   dbf COUNTERPART_CARDS → card_counterpart 表（牌库等效）
│   ├── card_related/          #   dbf RELATED_CARDS → card_related 表（卡牌关联）
│   ├── card_text/             #   文本渲染管线
│   ├── card_registry/         #   CARD asset 字段发现 → card_registry.toml
│   ├── tag_registry/          #   tag 发现 → 标注 → tag_registry.toml
│   ├── tag_code_refs/         #   tag 代码引用 → tag_code_refs.toml
│   ├── set_registry/          #   系列提取 → set_registry.toml
│   ├── card_image/            #   卡图渲染管线
│   └── card_field/            #   [计划] MATERIALIZED VIEW — 字段求值结果（搜索直接查此表）
│
├── schema/                    # 跨层数据格式 — 配置文件格式 + PG 表定义
│   ├── config/                #   人手可编辑的 TOML 格式定义（config/ 目录下的文件）
│   │   ├── tag_registry.md
│   │   ├── card_registry.md
│   │   ├── set_registry.md
│   │   └── card_schema.md
│   ├── artifact/              #   管线产出的 TOML 格式定义（artifacts/ 目录下的文件）
│   │   └── tag_code_refs.md
│   └── pg/                    #   PG 表 DDL 与列定义
│       ├── version.md
│       ├── card_raw.md
│       ├── card_tag.md
│       ├── card_text.md
│       ├── card_counterpart.md
│       └── card_related.md
│
├── web/                       # Web 应用
│   ├── editor/                #   tag 标注编辑器
│   ├── cards/                 #   卡牌浏览器
│   └── search/                #   搜索查询语言
│
├── tools/                     # 外部工具
│   └── injector/              #   DLL IL 注入工具
│
└── infra/                     # 基础设施
    ├── pg/                    #   PG 连接、生命周期、全局 schema 总览
    ├── product_db/            #   product.db protobuf 解析
    ├── paths/                 #   路径解析（游戏目录 + 项目根目录）
    ├── strings/               #   游戏文本 TSV 加载
    ├── dbf/                   #   dbf.unity3d asset 提取
    ├── base/                  #   InfraModule 基类（哨兵 + is_error + error_message + _err）
    ├── enum_extractor/        #   enum_extractor.exe 子进程封装
    └── logging/               #   日志与错误追踪
```

## 分层逻辑

**pipeline/** — 数据从哪里来、怎么处理、存成什么样。每个 step 目录自包含处理逻辑，不引用其他 step 的内部细节。表定义和数据格式引用 `schema/` 而非内联。

**schema/** — 跨层数据格式定义。配置文件格式（TOML 字段/类型/约束）和 PG 表定义（DDL/列/索引）。无需管道即可独立理解数据结构，被 pipeline 和 web 共同依赖。

**web/** — 用户界面。API route + 前端页面 + 交互逻辑。依赖 schema/ 的数据格式，但不参与数据处理。

**infra/** — 横切关注点。PG 连接管理、product.db 解析、版本管理。被多个资产和 web 共用。

## 每个 spec 的常规文件

```
pipeline/<name>/
├── spec.md              # 主 spec：管道处理逻辑
└── <topic>.md           # 复杂子话题的独立文件（可选）
```

简单 module 可能只有一个 `spec.md`；复杂 module（如 tag_registry）可以有多个 topic 文件。

## 版本标识

所有 pipeline step 用 `version_name + core_hash` 联合判重/判新，与 PG `version` 表的业务语义一致。`version.id` 是内部自增整数，不在 spec 中暴露给外部。

## 与代码的关系

1. **Spec 定义目标行为** — 代码应该做成什么样，以 spec 为准
2. **代码反映当前状态** — 可能落后于 spec、可能有 spec 未覆盖的细节
3. **两者冲突时** — 判断是 spec 过时还是代码没跟上，通常按 spec 修正代码
4. **工作顺序** — 先读 spec 理解设计意图 → 再读代码看实现是否匹配
