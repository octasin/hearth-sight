# PROXY_GALAKROND (1190)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

PROXY_GALAKROND 是卡拉克隆德（Galakrond）机制的一个辅助 tag。它挂载在 Player 实体上，存储当前对局中"代理"卡拉克隆德实体的 ID——用于在关键词 tooltip 中将 EMPOWER 关键词重定向到对应职业的卡拉克隆德变体。

客户端消费代码在 `TooltipPanelManager` 的关键词 tooltip 处理逻辑中。当系统检测到 EMPOWER 关键词需要渲染 tooltip 时：

1. 检查当前玩家实体是否有 `PROXY_GALAKROND` tag（`player5.HasTag(GAME_TAG.PROXY_GALAKROND)`）
2. 若有，读取其值（`player5.GetTag(GAME_TAG.PROXY_GALAKROND)`），作为实体 ID 找到对应的卡拉克隆德代理实体
3. 根据该代理实体的职业（Class）选择正确的 EMPOWER 关键词变体（`GetEmpowerTagByClass(entity8.GetClass())`）

这是因为卡拉克隆德在不同职业中表现为不同的卡牌（战士的、牧师的、盗贼的等），但 EMPOWER 关键词是通用的——PROXY_GALAKROND 桥接了通用关键词到具体职业的卡拉克隆德实例。

纯运行时 tag——dbf 无任何记录（CARD_TAG 返回 0 条）。写入方未在客户端代码中找到——推测由服务端在卡拉克隆德对局中设置。

### 值的来源

纯运行时——dbf 无记录。推测由服务端在卡拉克隆德相关对局中动态设置，指向卡拉克隆德代理实体的 ID。

### 生命周期

对局开始时由服务端设置（如果对局包含卡拉克隆德），对局中不变。客户端只读取。

## 代码引用

### TooltipPanelManager.cs — EMPOWER 关键词 tooltip（行：2007-2011）
```csharp
if (tag == GAME_TAG.EMPOWER && SceneMgr.Get().GetMode() == SceneMgr.Mode.GAMEPLAY)
{
    int controllerId6 = entityBase.GetControllerId();
    Player player5 = GameState.Get().GetPlayer(controllerId6);
    if (player5 != null && player5.HasTag(GAME_TAG.PROXY_GALAKROND))
    {
        Entity entity8 = GameState.Get().GetEntity(player5.GetTag(GAME_TAG.PROXY_GALAKROND));
        tag = this.GetEmpowerTagByClass(entity8.GetClass());
    }
}
```
在游戏模式（非收藏）中渲染 EMPOWER tooltip 时，通过 Player 上的 PROXY_GALAKROND 找到卡拉克隆德代理实体，根据其职业获取对应的 EMPOWER 变体关键词。例如，战士的卡拉克隆德会显示"Empower: Galakrond, the Unbreakable"，而牧师的会显示"Empower: Galakrond, the Wretched"。

### GAME_TAG.cs — 枚举定义
```csharp
PROXY_GALAKROND = 1190,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EMPOWER | 1263 | 同上下文：PROXY_GALAKROND 用于将 EMPOWER 关键词重定向到职业特定的卡拉克隆德变体 |
| GALAKROND_IN_PLAY | 1194 | 同机制：卡拉克隆德体系的核心 tag，标记卡拉克隆德在场 |

## 值语义

**类型**：数值（实体 ID 引用）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无卡拉克隆德代理——EMPOWER 使用通用关键词 |
| >0 | 卡拉克隆德代理实体的 ID——用于根据其职业定向 EMPOWER 变体 |
