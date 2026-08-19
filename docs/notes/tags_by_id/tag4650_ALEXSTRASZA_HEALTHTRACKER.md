# ALEXSTRASZA_HEALTHTRACKER (4650)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：ALEXSTRASZA_HEALTHTRACKER 是阿莱克丝塔萨生命值追踪 tag——与 Alexstrasza 相关卡牌效果的生命值追踪有关。炉石中 Alexstrasza 有多个版本（经典版将英雄生命值设为 15、Alexstrasza the Life-Binder 造成 8 点伤害等），此 tag 推测用于服务端追踪受 Alexstrasza 效果影响的实体的生命值状态。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用，dbf 中也无任何记录（CARD_TAG 为 0，无 KEYWORD_TEXT 等）。此 tag 的赋值和消费逻辑完全在服务端。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2017）
```csharp
ALEXSTRASZA_HEALTHTRACKER = 4650,
```

## 关联 tag

无明确关联 tag（无 dbf 记录，无客户端代码引用可追踪关联）。
