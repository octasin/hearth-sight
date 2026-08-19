# HIDE_WATERMARK (1107)

## 机制

隐藏卡牌上的水印图案。挂载在实体（Entity）或实体定义（EntityDef）上，布尔型 tag。

Actor 在渲染卡牌水印时检查此 tag：如果 EntityDef 或 Entity 拥有此 tag，水印的 alpha 透明度设为 0（完全不可见）；否则设为 1（正常显示）。检查顺序为 EntityDef || Entity（任一为真即隐藏）。

通过脚本查 CARD_TAG.json，共有 6409 条记录，tag value 几乎全部为 1（还有 4629 和 37346 两个值），isReferenceTag=0。6409 条记录对应大约 6409 张卡牌，说明这是大规模应用的卡牌属性——大多数卡牌可能都有 HIDE_WATERMARK=1 配置。

### 值的来源

dbf 静态数据（CARD_TAG 中 6409 条记录）。卡牌设计时在 dbf 中定义是否隐藏水印。

### 生命周期

卡牌初始化时从 dbf 加载，对局中不变。

## 代码引用

### Actor.cs — 水印透明度检查（行：4763-4766）
```csharp
float a;
if ((this.m_entityDef != null && this.m_entityDef.HasTag(GAME_TAG.HIDE_WATERMARK))
    || (this.m_entity != null && this.m_entity.HasTag(GAME_TAG.HIDE_WATERMARK)))
{
    a = 0f;
}
else
{
    a = 1f;  // 正常显示水印
}
```
双重检查 EntityDef（静态定义）和 Entity（运行时实体）。任一为真即隐藏水印（alpha=0）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| （无直接关联 tag） | — | 纯视觉 tag，与其他 UI tag 无逻辑关联 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常显示卡牌水印（如系列水印、核心系列图标等） |
| 1 | 隐藏水印——卡牌不显示水印图案 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 6409 条记录中值 4629 和 37346 的含义——是否对服务端有不同语义（客户端 HasTag 只看存在性，三个值行为相同） | distinct values 有三个值：[1, 4629, 37346] | 可能有不同服务端含义（不同水印类型对应不同值），但客户端只做二值判断 |
| 2 | 卡牌水印 texture 的具体来源和样式（Core 系列水印 vs 扩展包水印 vs 其他） | actor 渲染逻辑细节 | 代码仅控制透明度，不更换 texture——说明水印是基础资源，此 tag 只决定是否显示 |
| 3 | 为什么 6409 条（绝大多数）卡牌配置了 HIDE_WATERMARK=1——是默认行为，还是特意为每张卡配置 | 数据特征 | 可能意味着"显示水印"是少数派（经典/促销卡），大多数卡牌主动隐藏水印以保持简洁 |
