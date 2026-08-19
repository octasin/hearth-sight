# MAIN_HAND_WEAPON_ENTITY (334)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site | 🔵 客户端可验证
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

MAIN_HAND_WEAPON_ENTITY 存储玩家当前装备的"主手武器"的实体 ID。它是一个引用型 tag——值不是状态或属性，而是指向另一个游戏实体的 ID。客户端通过 `Player.GetMainHandWeapon()` 读取此 tag 的值，然后调用 `GameState.Get().GetEntity()` 将实体 ID 解析为实际的武器 Entity 对象。

此 tag 与 `OFF_HAND_WEAPON_ENTITY`（推测为相邻 tag）配对，支持双持武器的英雄（如盗贼）。Player 类同时提供了 `GetOffHandWeapon()` 方法（行 609-611），使用相同模式读取副手武器实体。

dbf 无记录——此 tag 是纯运行时 tag。推测由服务端在玩家装备武器时写入值（武器实体的 ID），卸下武器时清除或更新。写入方未在客户端代码中。

### 值的来源

运行时由服务端设置。值是对局中武器实体的 ID——每个实体在对局中有唯一 ID，此 tag 存储这个引用。

### 生命周期

推测玩家装备武器时服务端写入武器实体 ID，武器被摧毁/替换时更新。对局过程中随装备状态变化而改变。

## 代码引用

### Player.cs — `GetMainHandWeapon()`（行：597-600）

```csharp
public Entity GetMainHandWeapon()
{
    return GameState.Get().GetEntity(base.GetTag(GAME_TAG.MAIN_HAND_WEAPON_ENTITY));
}
```

Player 类提供便捷方法：读取 tag 值（实体 ID），通过 `GameState.Get().GetEntity()` 解析为实际的 Entity 对象。与相邻的 `GetOffHandWeapon()`（行 609-611）使用完全相同的模式读取 `OFF_HAND_WEAPON_ENTITY`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OFF_HAND_WEAPON_ENTITY | 推测相邻 | 双持系统的副手武器对应 tag。Player 类中相邻方法使用相同模式读取 |

## 值语义

**类型**：引用（实体 ID）

| 值 | 含义 |
|----|------|
| 正整数 | 指向对局中某个武器实体的 ID |
| 0 | 推测为无装备武器状态 |
