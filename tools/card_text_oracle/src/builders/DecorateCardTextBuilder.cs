public class DecorateCardTextBuilder : CardTextBuilder
{
	public override string BuildCardTextInHand(Entity entity)
	{
		string text = TextUtils.TryFormat(CardTextBuilder.GetRawCardTextInHand(entity.GetCardId()), entity.GetTag(GAME_TAG.COST), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2));
		return TextUtils.TransformCardText(entity, text);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		if (!(entity.GetCardTextHistoryData() is DecorateCardTextHistoryData decorateCardTextHistoryData))
		{
			Log.All.Print("DecorateCardTextBuilder.BuildCardTextInHistory: entity {0} does not have a DecorateCardTextHistoryData object.", entity.GetEntityId());
			return string.Empty;
		}
		string text = TextUtils.TryFormat(CardTextBuilder.GetRawCardTextInHand(entity.GetCardId()), decorateCardTextHistoryData.m_cost, decorateCardTextHistoryData.m_decorationProgress);
		return TextUtils.TransformCardText(entity, decorateCardTextHistoryData, text);
	}

	public override CardTextHistoryData CreateCardTextHistoryData()
	{
		return new DecorateCardTextHistoryData();
	}
}
