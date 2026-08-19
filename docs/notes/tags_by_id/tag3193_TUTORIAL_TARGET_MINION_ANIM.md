# TUTORIAL_TARGET_MINION_ANIM (3193)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：此 tag 与新手教程（Tutorial）相关，推测控制教程中引导玩家将操作目标指向随从时的指示动画。"TARGET_MINION_ANIM" 暗示教程要求玩家选择一个随从作为目标时播放的引导动画。与 TUTORIAL_TARGET_OPPONENT_ANIM (3192) 同属教程目标指示系列。

具体动画内容、触发时机由服务端控制，客户端无消费代码。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1981）

```csharp
TUTORIAL_TARGET_MINION_ANIM,
```

注：TUTORIAL_TARGET_MINION_ANIM 在 GAME_TAG.cs 中未显写 `= 3193`，其值为隐式枚举序号。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TUTORIAL_TARGET_OPPONENT_ANIM | 3192 | 同为 TUTORIAL_TARGET_*_ANIM 系列的教程指示动画 tag |
| TUTORIAL_PLAY_MINION_ANIM | 3195 | 同为 Tutorial 相关动画 tag |
