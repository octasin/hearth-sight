# SILENCE (339)

## 机制

SILENCE 是"沉默"关键字（KEYWORD_TEXT 记录：`m_name: "GLOBAL_KEYWORD_SILENCE"`）。推测具有此关键字的卡牌在打出时可以沉默一个随从——移除其卡牌文本和附魔效果（此描述来自游戏常识，客户端代码中无直接实现）。

客户端代码中未找到此 tag 的直接消费逻辑——4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。沉默的具体实现（移除附魔、清除 buff）由服务端 power 脚本控制，客户端不可得。

值的来源：CARD_TAG.json 中有 69 条记录（均为 `tagValue: 1`），其中 50 条带 `isReferenceTag: 1`（被其他卡牌引用——推测这些卡牌通过与沉默交互产生关联）、19 条带 `isPowerKeywordTag: 1`（直接拥有沉默关键字）。KEYWORD_TEXT.json 中有 1 条本地化记录。大量记录表明这是一个广泛使用的关键字 tag。

注意：GAME_TAG.cs 中还存在 `LETTUCE_KEYWORD_SILENCE = 2631`，这是佣兵模式中的沉默关键字变体。

### 生命周期

生命周期由服务端控制——客户端代码中无读写此 tag 的逻辑。推测在卡牌初始化时根据 dbf 数据设置，对局过程中不变。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1121）
```csharp
SILENCE = 339,
```

客户端 4093 个 .cs 文件中未找到 HasTag/GetTag/SetTag/HasCardTag 对 SILENCE (339) 的调用。消费逻辑在服务端。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_KEYWORD_SILENCE | 2631 | 佣兵模式的沉默关键字变体（GAME_TAG.cs 行 877） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 卡牌直接具有沉默关键字（isPowerKeywordTag），或被其他卡牌引用为与沉默相关（isReferenceTag） |
| 0 | 无沉默关键字 |
