# enum_extractor — DLL 枚举提取工具

C# 控制台程序，用 Mono.Cecil 直接从 `Assembly-CSharp.dll` 读取枚举定义，输出 `{value: name}` JSON。

## 用法

```
enum_extractor <dll_path> <enum_type_name>
```

- `<dll_path>` — `Assembly-CSharp.dll` 的完整路径
- `<enum_type_name>` — 枚举类型名，不含命名空间。支持嵌套类型，用 `.` 分隔（如 `TAG_RACE`、`RewardItem.UnlockableGameMode`）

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
