# FX_DATANUM_1 (1436)

> **Tier 2** — 三无 tag | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，"FX_DATANUM_1" 是一个视觉效果数据标记。"FX" = Effects（视觉效果），"DATANUM_1" 暗示这是一个通用数据槽位——用于向视觉特效系统传递整数参数。推测此类 tag（FX_DATANUM_1 ~ FX_DATANUM_N）为 PFX/SpellController 等客户端特效组件提供参数，如粒子颜色、轨迹长度、缩放值等。

此 tag 的枚举值 1436 位于 1400+ 区段。客户端无代码引用，dbf 无记录——这也符合"纯运行时参数 tag"的特征，因为视觉参数通常不会存储在静态 dbf 中。行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1931）
```csharp
FX_DATANUM_1 = 1436,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FX_DATANUM_2 | 不详 | 同族——推测为 FX_DATANUM 系列的下一个槽位（推测） |
