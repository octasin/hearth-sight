# enum_extractor — DLL 枚举提取工具

从 `Assembly-CSharp.dll` 直接读取枚举类型，输出 `{value: name}` JSON 到 stdout。替代 ilspycmd 反编译 + C# 文本解析的间接路径。

## CLI

```
enum_extractor <dll_path> <enum_type_name>
```

| 参数 | 说明 |
|------|------|
| `<dll_path>` | `Assembly-CSharp.dll` 的路径 |
| `<enum_type_name>` | 枚举类型名，不含命名空间（如 `GAME_TAG`） |

## 输出

stdout：JSON object，key 为枚举值（`int` → `string`），value 为枚举名。

```json
{"0": "INVALID", "1": "TAG_ONE", "2": "TAG_TWO"}
```

- 正常退出码 `0`
- 异常退出码 `1`，错误信息写 stderr

## 实现

C# 控制台程序，`Mono.Cecil` 读 DLL 元数据：

1. `AssemblyDefinition.ReadAssembly(dll_path, ReadWrite=false)` 打开 DLL
2. `module.Types` 中按 `type.Name == enum_type_name && type.IsEnum` 匹配
3. 遍历 `type.Fields`（跳过 `SpecialName` 的 `value__` 字段），取 `field.Name` + `field.Constant`
4. `JsonSerializer.Serialize` 输出到 stdout

## 错误处理

| 场景 | 退出码 | stderr |
|------|--------|--------|
| DLL 不存在 / 无法读取 | 1 | `DLL not found: <path>` |
| 枚举类型未找到 | 1 | `Enum type not found: <name>` |
| 类型存在但不是枚举 | 1 | `Type <name> is not an enum` |
| Cecil 异常 | 1 | `Error: <message>` |

## 消费者

| 模块 | 用途 |
|------|------|
| `infra/enum_extractor/` | Python 封装，供 asset 管道调用 |
| `pipeline/tag_registry/` | 通过 `infra/enum_extractor/` 间接使用 |
| `pipeline/set_registry/` | 通过 `infra/enum_extractor/` 间接使用 |

## 目录

```
specs/tools/enum_extractor/
└── spec.md
tools/src/enum_extractor/
├── enum_extractor.csproj
├── Program.cs
└── CLAUDE.md
tools/bin/
└── enum_extractor.exe
```

## 构建

```bash
cd tools/src/enum_extractor
rm -rf bin obj
dotnet build -c Release -r win-x64
cp bin/Release/net10.0/win-x64/enum_extractor.exe ../../bin/enum_extractor.exe
```

项目文件参照 `tools/src/injector/injector.csproj`：`net10.0` + `Mono.Cecil 0.11.6`。

## 不做的

- 嵌套枚举（`OuterClass.InnerEnum`）——当前无需求
- 命名空间限定（`Namespace.EnumName`）——当前所有目标枚举均无命名空间冲突
