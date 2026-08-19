# MULTIPLE_CLASSES (476)

## 机制

多职业卡牌标记——以位掩码形式存储卡牌所属的所有职业。当一张卡牌属于多个职业时（如通灵学园的 dual-class 卡），此 tag 替代 CLASS (199) 来标记所有职业。

### 位掩码解码逻辑

`EntityBase.GetClasses()` 是核心解码逻辑：

1. 读取 `MULTIPLE_CLASSES` 值（uint）
2. 若为 0（单一职业）：回退到 `CLASS` tag，读取单个 TAG_CLASS 值
3. 若非 0（多职业）：按 bit 遍历 uint 值
   - 从 bit 0 开始（但 bit 0 跳过，bit 1 对应 TAG_CLASS 枚举值 1 = DEATHKNIGHT）
   - 每个置 1 的 bit 对应的索引即为一个职业枚举值
   - 所有解码的职业加入 classes 列表

`HasClass()` 和 `IsMultiClass()` 均委托给 `GetClasses()` 判断。

### 消费端

- **EntityBase.GetClasses()**：核心位掩码解码，被所有职业判断方法调用
- **Player.SetHero()**：换英雄时若 KEEP_HERO_CLASS，将旧英雄的 MULTIPLE_CLASSES 复制到新英雄
- **GuestHeroPickerButton.SetupClassIconAndName()**：根据 MULTIPLE_CLASSES > 0 判断是否多职业，UI 布局随之变化（隐藏职业图标、调整标签位置）
- **Card.cs tag 变化处理**：tag 变化事件中过滤 MULTIPLE_CLASSES（不做特殊处理）

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 383 条记录，56 个 distinct bitmask 值。

### 生命周期

- 对局开始：从 dbf 初始化（卡牌定义的职业属性）
- 英雄替换时：Player.SetHero() 在 KEEP_HERO_CLASS 条件下复制
- 对局中：通常不变（职业是卡牌的静态属性）
- 客户端：GetClasses() / HasClass() / IsMultiClass() 查询

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
// Token: 0x04010B5C RID: 68444
MULTIPLE_CLASSES,
// sequential ID = 476
```

### EntityBase.cs — `GetClasses()`（行 1020）
```csharp
public virtual void GetClasses(IList<TAG_CLASS> classes)
{
    classes.Clear();
    uint num = (uint)this.GetTag(GAME_TAG.MULTIPLE_CLASSES);
    if (num == 0U)
    {
        TAG_CLASS tag = (TAG_CLASS)this.GetTag(GAME_TAG.CLASS);
        if (tag != TAG_CLASS.INVALID)
        {
            classes.Add(tag);
            return;
        }
    }
    else
    {
        int num2 = 1;
        while (num != 0U)
        {
            if (1U == (num & 1U))
            {
                classes.Add((TAG_CLASS)num2);
            }
            num >>= 1;
            num2++;
        }
    }
}
```
核心位掩码解码：MULTIPLE_CLASSES=0 时回退到 CLASS；非零时按 bit 遍历解码所有职业。

### EntityBase.cs — `HasClass()` / `IsMultiClass()`（行 1046-1057）
```csharp
public bool HasClass(TAG_CLASS tagClass)
{
    this.GetClasses(EntityBase.s_allowedClasses);
    return EntityBase.s_allowedClasses.Contains(tagClass);
}

public bool IsMultiClass()
{
    this.GetClasses(EntityBase.s_allowedClasses);
    return EntityBase.s_allowedClasses.Count > 1;
}
```
两者均委托给 GetClasses()——HasClass 判断是否包含指定职业，IsMultiClass 判断是否多职业卡牌。

### Player.cs — `SetHero()`（行 454）
```csharp
hero.SetTag(GAME_TAG.MULTIPLE_CLASSES, this.m_hero.GetTag(GAME_TAG.MULTIPLE_CLASSES));
```
换英雄时，若新英雄设置了 KEEP_HERO_CLASS，将旧英雄的 MULTIPLE_CLASSES 值复制到新英雄。

### GuestHeroPickerButton.cs — `SetupClassIconAndName()`（行 40）
```csharp
bool flag = ((entityDef != null) ? entityDef.GetTag(GAME_TAG.MULTIPLE_CLASSES) : 0) > 0;
Transform parent = flag ? this.m_bones.m_classLabelNoIcon : this.m_bones.m_classLabelOneLine;
this.m_classLabel.transform.parent = parent;
this.m_classLabel.transform.localPosition = Vector3.zero;
this.m_classLabel.transform.localScale = Vector3.one;
this.m_labelGradient.transform.parent = this.m_bones.m_gradientOneLine;
this.m_labelGradient.transform.localPosition = Vector3.zero;
this.m_labelGradient.transform.localScale = Vector3.one;
this.m_heroClassIcon.SetActive(!flag);
```
酒馆战棋嘉宾英雄选择按钮中，MULTIPLE_CLASSES > 0 时隐藏职业图标、使用无图标布局。

### Card.cs — tag 变化处理（行 3063）
```csharp
if (tag != GAME_TAG.MULTIPLE_CLASSES)
{
    if (tag != GAME_TAG.HERO_POWER_DISABLED)
    {
        goto IL_A24;
    }
    // ... HERO_POWER_DISABLED 处理 ...
}
```
tag 变化事件中过滤 MULTIPLE_CLASSES——对此 tag 的变化不做特殊处理。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CLASS | 199 | 单一职业——MULTIPLE_CLASSES=0 时回退到 CLASS |
| TAG_CLASS | enum | 职业枚举——位掩码的位索引对应 TAG_CLASS 枚举值（DEATHKNIGHT=1, DEMONHUNTER=2, ...） |
| KEEP_HERO_CLASS | 3382 | 英雄替换时保留职业——触发 MULTIPLE_CLASSES 的跨英雄复制 |

## 值语义

**类型**：位掩码（uint）

| 值 | 含义 |
|----|------|
| 0 | 单职业——使用 CLASS tag 判断 |
| 1-N | 位掩码——bit n 置 1 表示该卡属于 TAG_CLASS 枚举值 n 对应的职业 |

dbf 中 383 条记录，56 个 distinct bitmask 值。全部 isReferenceTag=0（非引用 tag）。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | MULTIPLE_CLASSES 的值由谁在服务端写入 | 客户端代码只读不写（SetTag 仅出现在 Player.SetHero 的复制场景，非原始赋值） | dbf 中有 383 条记录，推测服务端根据 dbf 初始化 |
