# ADDITIONAL_PLAY_REQS_2 (516)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能为卡牌提供第二组额外的打出条件（Additional Play Requirements），与 ADDITIONAL_PLAY_REQS_1 (515) 配套使用。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用，具体行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1319）

```csharp
ADDITIONAL_PLAY_REQS_2,
```

注：此枚举项未显式赋值，按 C# 枚举规则在 ADDITIONAL_PLAY_REQS_1 = 515 之后自动递增为 516。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ADDITIONAL_PLAY_REQS_1 | 515 | 同一系统的第一组额外打出条件 |
