# CTHUN_HEALTH_BUFF (3053)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：此 tag 与克苏恩（C'Thun）体系相关，推测记录克苏恩 buff 赋予的生命值增益数值。"CTHUN" 前缀与 CTHUN_TAUNT_BUFF (3034)、CTHUN_ATTACK_BUFF (3054) 同属克苏恩机制体系。推测此 tag 存储克苏恩触发效果时为随从增加的生命值量。具体写入时机和数值由服务端控制，客户端无消费代码。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1271）

```csharp
CTHUN_HEALTH_BUFF = 3053,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CTHUN_TAUNT_BUFF | 3034 | 同为 CTHUN 前缀的 buff 类型 tag，推测同属克苏恩数值增益体系 |
| CTHUN_ATTACK_BUFF | 3054 | 同为 CTHUN 前缀的 buff 类型 tag，推测同属克苏恩数值增益体系 |
