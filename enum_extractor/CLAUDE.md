# enum_extractor — DLL 枚举提取工具

C# 控制台程序，用 Mono.Cecil 直接从 `Assembly-CSharp.dll` 读取枚举定义，输出 `{value: name}` JSON。

## 用法

```
enum_extractor <dll_path> <enum_type_name>
```

- `<dll_path>` — `Assembly-CSharp.dll` 的完整路径
- `<enum_type_name>` — 枚举类型名，用 `.` 分隔。两级解析：
  1. **简单名搜索**：首段作顶层类型名，后续段作嵌套链（如 `TAG_RACE`、`RewardItem.UnlockableGameMode`）
  2. **命名空间限定搜索**（fallback）：简单名搜不到时，尝试将前 k 段视为命名空间（如 `Assets.Card.CardTextBuilderType` → namespace `Assets`、类型 `Card`、嵌套 `CardTextBuilderType`）

## 构建

```bash
cd tools/src/enum_extractor
rm -rf bin obj
dotnet build -c Release -r win-x64
cp bin/Release/net10.0/win-x64/enum_extractor.exe ../../bin/enum_extractor.exe
cp bin/Release/net10.0/win-x64/enum_extractor.dll ../../bin/enum_extractor.dll
cp bin/Release/net10.0/win-x64/enum_extractor.runtimeconfig.json ../../bin/enum_extractor.runtimeconfig.json
cp bin/Release/net10.0/win-x64/enum_extractor.deps.json ../../bin/enum_extractor.deps.json
```

## 消费者

- `infra/enum_extractor/` — Python 封装，供 pipeline step 调用
- `pipeline/tag_registry/` — 通过 infra 封装间接使用
- `pipeline/set_registry/` — 通过 infra 封装间接使用
