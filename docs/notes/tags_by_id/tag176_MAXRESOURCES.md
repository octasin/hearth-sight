# MAXRESOURCES (176)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 records
> `_query_card_tag.py` → 0 cards | **三无 tag** -- 无代码、无 dbf、无字符串

## 机制

从名称推断：控制玩家的最大法力水晶数量上限。推测服务端在玩家获得法力水晶时检查此值，确保当前法力水晶总数不超过上限。标准对局中此值公知为 10。当玩家已有 10 颗法力水晶时，尝试增加法力水晶的效果不会生效或触发替代效果。

客户端代码不可得 -- `_query_tag_index.py` 在 4093 个 .cs 文件中未找到 HasTag/GetTag/SetTag 引用。写入方由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：123）

```csharp
MAXRESOURCES = 176,
MAXRESOURCES_BLOOD = 2188,
MAXRESOURCES_FROST,
MAXRESOURCES_UNHOLY,
MAXRESOURCES_DEATH,
```

MAXRESOURCES 与四个死亡骑士符文上限 tag（BLOOD/FROST/UNHOLY/DEATH）同区域定义，命名模式一致，暗示 MAXRESOURCES 系列控制不同类型资源的上限。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RESOURCES | 26 | 当前法力水晶数量，受 MAXRESOURCES 上限约束 |
| RESOURCES_USED | 25 | 本回合已使用的法力水晶 |
| TEMP_RESOURCES | 295 | 临时法力水晶（如幸运币），也受 MAXRESOURCES 约束 |
| MAXRESOURCES_BLOOD | 2188 | 死亡骑士鲜血符文最大数量，同命名模式 |
| MAXRESOURCES_FROST | 2189 | 死亡骑士冰霜符文最大数量 |
| MAXRESOURCES_UNHOLY | 2190 | 死亡骑士邪恶符文最大数量 |
| MAXRESOURCES_DEATH | 2191 | 死亡骑士死亡符文最大数量 |
