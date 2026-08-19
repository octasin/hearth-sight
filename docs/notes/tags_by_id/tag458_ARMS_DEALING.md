# ARMS_DEALING (458)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 可能与"军火交易"（Arms Dealing）效果有关——可能是战士职业的一张卡牌或效果，涉及武器相关的增益机制。

推测用法：可能标记某张卡牌具有"军火交易"效果，或追踪武器交易/装备相关的状态。

此 tag 在客户端 C# 代码中无任何 HasTag/GetTag/SetTag 调用，仅存在于枚举定义中。值的写入和读取逻辑推测完全由服务端控制，客户端不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1291）
```csharp
ARMS_DEALING = 458,
```

## 关联 tag

无明确关联 tag。由于名称涉及"Arms"（武器），可能与武器相关 tag（如 DURABILITY、WINDFURY 等）有关联，但无代码证据。
