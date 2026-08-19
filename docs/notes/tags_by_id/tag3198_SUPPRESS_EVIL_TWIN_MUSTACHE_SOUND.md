# SUPPRESS_EVIL_TWIN_MUSTACHE_SOUND (3198)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：SUPPRESS_EVIL_TWIN_MUSTACHE_SOUND 是抑制 Evil Twin（邪恶双子）胡子装饰音效的 tag。属于 SUPPRESS_* 系列声音抑制标记——EVIL_TWIN_MUSTACHE (2611) 是相关的外观装饰 tag。此 tag 范围极窄，仅控制一种特定装饰的音效。无客户端消费代码，无 dbf 记录。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：491）
```csharp
SUPPRESS_EVIL_TWIN_MUSTACHE_SOUND = 3198,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EVIL_TWIN_MUSTACHE | 2611 | 关联的外观装饰 tag——Evil Twin 胡子装饰 |
| SUPPRESS_ALL_SUMMON_VO | 1458 | 同属 SUPPRESS_* 系列——抑制所有召唤语音 |
| SUPPRESS_DEATH_SOUND | 959 | 同属 SUPPRESS_* 系列——抑制死亡音效 |
| SUPPRES_ALL_SOUNDS_FOR_ENTITY | 3093 | 同属声音抑制系列——抑制实体的所有声音 |
| DONT_SUPPRESS_SUMMON_VO | 2440 | 反抑制标记——覆盖 SUPPRESS_* 效果 |
