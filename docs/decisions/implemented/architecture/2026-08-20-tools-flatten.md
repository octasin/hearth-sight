# Decision: tools 扁平化与 alphatool 归位（W3 ① 第一步：纯搬运）

Status: implemented

## Problem

tools/src/ 中间层是旧独立仓库时代的遗物（P2 吸收后已无独立 .git，tools/AGENTS.md 的
"独立仓库需单独提交"注记是过期文案）；injected/ 命名与部署名 alphatool 不一致；
docs/specs/tools/injected/ 同名漂移。工具身份定性此前从未成文：用户澄清——
**injector + AlphaToolRuntime + alphatool 合起来才是一个工具**（注入子系统）：
alphatool 是注入体源码，编译进 AlphaToolRuntime.dll（对着游戏 BCL），injector 把
该 DLL 入口注入 Assembly-CSharp.dll，三件缺一不可；enum_extractor 是唯一另一个
独立工具。

## Decision

纯搬运提交（与 build.py 新工具链分离，diff 近乎全 rename 最利审阅）：四个工程目录
git mv 至 tools/ 平级（injected→alphatool 更名，docs/specs/tools/injected→alphatool
同步）；未跟踪的 bin/obj 构建产物随行搬移；AlphaToolRuntime.csproj 的 11 处
`..\injected\` Compile 链接改 `..\alphatool\`；injector/test.py 路径链去层；render.py
过时错误串更新；tools/AGENTS.md 重写（删过期独立仓库注记，落**源码布局图 + 注入
子系统定性**——目录平级仅为布局非工具边界，bin/ 的 alphatool/injector 拆分是部署
功能性拆分非身份拆分）；8 份 spec/AGENTS 文本路径同步。残留 tools/src 引用仅存于
_import 冷冻区迁移计划（豁免校验，不改）。

## Alternatives considered

**物理分组（tools/inject/{三件套}）。** 迁移计划定扁平；嵌套徒增路径长度，定性交给
AGENTS 结构图即可。

**injected 保持旧名。** 与 bin/alphatool/、spec 术语三处不一致，且 injected 是
被动语态误名（它是注入体本体，不是"被注入的东西"）。

## Consequences

构建链零变化验证通过：三工程 dotnet build 0 错误、全量 1237 passed、verify 绿。
约束: 本提交后 tools/ 根即工具源区（无 src/ 中间层），build.py（① 第二步）按此
布局编写。
