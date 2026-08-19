# TUTORIAL_PLAY_MINION_ANIM (3195)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：此 tag 与新手教程（Tutorial）相关，推测控制教程中引导玩家打出一张随从牌时的指示动画。"PLAY_MINION_ANIM" 暗示教程要求玩家从手牌中打出一张随从时播放的引导动画。

与 TUTORIAL_TARGET_MINION_ANIM (3193)、TUTORIAL_TARGET_OPPONENT_ANIM (3192) 同属教程引导动画系列。具体动画内容、触发时机由服务端控制，客户端无消费代码。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1983）

```csharp
TUTORIAL_PLAY_MINION_ANIM = 3195,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TUTORIAL_TARGET_MINION_ANIM | 3193 | 同为 Tutorial 系列引导动画 tag |
| TUTORIAL_TARGET_OPPONENT_ANIM | 3192 | 同为 Tutorial 系列引导动画 tag |
