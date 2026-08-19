# TUTORIAL_HERO_POWER_TARGET_OPPONENT_ANIM (3197)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断：TUTORIAL_HERO_POWER_TARGET_OPPONENT_ANIM 是教程模式下控制英雄技能指向对手时的动画表现 tag。与 TUTORIAL_HERO_POWER_TARGET_MINION_ANIM (3196) 构成对称对——分别控制指向对手和指向随从的教程动画。属于 TUTORIAL_* 系列教程动画标记组（3192-3197），无客户端消费代码，无 dbf 记录。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1987）
```csharp
TUTORIAL_HERO_POWER_TARGET_OPPONENT_ANIM,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TUTORIAL_HERO_POWER_TARGET_MINION_ANIM | 3196 | 对称 tag——指向随从的教程动画 |
| TUTORIAL_TARGET_OPPONENT_ANIM | 3192 | 同系列——直接攻击对手的动画 |
| TUTORIAL_TARGET_MINION_ANIM | 3193 | 同系列——直接攻击随从的动画 |
| TUTORIAL_PLAY_MINION_ANIM | 3195 | 同系列——打出随从的动画 |
