# STARTHANDSIZE (29)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：控制游戏开始时玩家从牌库抽取的起始手牌数量。推测挂载在 Player 实体上，由服务端根据先后手身份在开局时设定。标准规则下先手 3 张、后手 4 张，不同游戏模式可能有不同配置。

客户端代码中无 HasTag/GetTag/SetTag 调用——起始手牌数的设定和抽牌逻辑由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：119）
```csharp
STARTHANDSIZE = 29,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAXHANDSIZE | 28 | ID 紧邻，同属手牌数量规则——MAXHANDSIZE 控制最大手牌数 |
