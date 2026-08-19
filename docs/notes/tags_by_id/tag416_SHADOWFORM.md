# SHADOWFORM (416)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — HasTag 消费代码存在

## 机制

SHADOWFORM 是一个布尔 tag，标记某个实体处于"暗影形态"。其唯一的客户端消费点位于 `Actor` 类的一个方法中，该方法批量检查多个视觉状态 tag（ENRAGED、IS_VAMPIRE、HEAVILY_ARMORED、IMMUNE、ELUSIVE、DIVINE_SHIELD、STEALTH、FROZEN、SHADOWFORM、DORMANT）以判断实体的视觉呈现状态。

代码中仅做 `HasTag` 检查并将结果赋给布尔变量 `flag9`，后续使用该变量控制角色模型的视觉表现（推测为暗影形态特有的材质或特效）。具体视觉效果由后续代码根据这些布尔标志综合决定，未在本代码块中展示。

写入方未在客户端代码中；推测值由服务端在卡牌效果触发时设置（如牧师英雄技能"暗影形态"）。

### 值的来源

服务端运行时写入。客户端仅读取（HasTag），未发现 SetTag 调用。

### 生命周期

对局中由服务端根据游戏状态动态设置——推测在牧师使用暗影形态类英雄技能后设为 1，仅在特定条件下变化。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1237）
```csharp
SHADOWFORM = 416,
```

### Actor.cs — 视觉状态标志批量检查（行：1661-1670）
```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag2 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
bool flag3 = this.m_entity.HasTag(GAME_TAG.HEAVILY_ARMORED);
bool flag4 = this.m_entity.HasTag(GAME_TAG.IMMUNE);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ELUSIVE);
bool flag6 = this.m_entity.HasTag(GAME_TAG.DIVINE_SHIELD);
bool flag7 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag8 = this.m_entity.HasTag(GAME_TAG.FROZEN);
bool flag9 = this.m_entity.HasTag(GAME_TAG.SHADOWFORM);
bool flag10 = this.m_entity.HasTag(GAME_TAG.DORMANT);
```
与其他视觉状态 tag 一起批量检查。`flag9` 的值决定暗影形态相关的视觉表现。具体消费这些 flag 的代码未在此片段中展示——仅展示 HasTag 读取点。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ENRAGED | 146 | 同代码块相邻，视觉状态标志 |
| STEALTH | 215 | 同代码块相邻，视觉状态标志 |
| DIVINE_SHIELD | 194 | 同代码块相邻，视觉状态标志 |
| DORMANT | 151 | 同代码块相邻，且有额外的 SpellType.DORMANT 判断逻辑 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非暗影形态——正常视觉呈现 |
| 1（或非零） | 暗影形态——对应的视觉特效/材质生效 |

dbf 无记录——纯运行时 tag，值由服务端根据游戏状态动态设置。
