# BACON_BOB_SKIN (2049)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> **🔵 客户端可验证**（HasTag 存在）
> `_query_dbf_tag.py` → 50 records (CARD_TAG.json 49, SUBSET_RULE.json 1) | `_query_card_tag.py` → 49 cards

## 机制

此 tag 是一个布尔标记，标识一张卡牌为酒馆战棋（Battlegrounds）鲍勃（Bob，即酒馆老板）皮肤——即酒馆老板的替代外观。

客户端的唯一消费方在 `RewardUtils` 的奖励可用性检查中：与 `BACON_SKIN` 并列检查——如果奖励卡含有 `BACON_BOB_SKIN` 且酒馆战棋模块未下载完成（`IsModuleReadyToPlay(DownloadTags.Content.Bgs)` 返回 false），则该奖励标记为不可用。这是防止在未安装 BGS 模块的环境下发鲍勃皮肤奖励的防护逻辑。

推测此 tag 的行为模式与 `BACON_SKIN`（英雄皮肤）类似：由 dbf 静态配置值（49 条 CARD_TAG 记录 + 1 条 SUBSET_RULE），用于收藏系统的皮肤识别和拥有权检查。但客户端代码中目前仅发现奖励系统的消费点，其他潜在消费点（如收藏过滤器）未在 index 中记录。

值由 dbf 静态配置。推测由服务端从 dbf 下发到卡牌实体。

## 代码引用

### RewardUtils.cs — 奖励可用性检查（行：574-580）
```csharp
			case Reward.Type.CARD:
			{
				CardRewardData cardRewardData = rewardData as CardRewardData;
				if ((GameUtils.GetCardHasTag(cardRewardData.CardID, GAME_TAG.BACON_SKIN) || GameUtils.GetCardHasTag(cardRewardData.CardID, GAME_TAG.BACON_BOB_SKIN)) && !gameDownloadManager.IsModuleReadyToPlay(DownloadTags.Content.Bgs))
				{
					flag2 = false;
				}
```
鲍勃皮肤与英雄皮肤并列：如果 BGS 模块未安装，含有 BACON_SKIN 或 BACON_BOB_SKIN 的卡牌奖励均不可用。

### GAME_TAG.cs — 枚举定义（行：473）
```csharp
	BACON_BOB_SKIN = 2049,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SKIN | 2038 | 同系统——英雄皮肤标记，在 RewardUtils 中并列检查，模式完全一致 |
| BACON_SKIN_PARENT_ID | 2039 | 同系统——英雄皮肤关联的父英雄 ID。推测鲍勃皮肤不关联此 tag（鲍勃皮肤无"父英雄"概念） |

## 值语义

**类型**：布尔（存在性标记）

| 值 | 含义 |
|----|------|
| 1（存在） | 此卡牌为酒馆战棋鲍勃皮肤 |
| 0 或不存在 | 非鲍勃皮肤 |

49 条 CARD_TAG 记录均值为 1。SUBSET_RULE 记录通过 `m_tagId=2049, m_minValue=1, m_maxValue=1` 筛选包含此 tag 的卡牌到子集中。客户端通过 HasTag 检查存在性。

## dbf

49 条 CARD_TAG 记录 + 1 条 SUBSET_RULE 记录。CARD_TAG 中：49 条记录对应 49 个唯一 cardId，全部值为 1。SUBSET_RULE 中使用 `m_ruleType=1`（is tag），`m_tagId=2049`，`m_minValue=m_maxValue=1`——将含有 BACON_BOB_SKIN 的卡牌纳入某个子集。无 `isReferenceTag` 或 `isPowerKeywordTag` 标记。
