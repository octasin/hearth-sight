public class ReferenceScriptDataNum1CardDBIDCardTextBuilder : CardTextBuilder
{
	public ReferenceScriptDataNum1CardDBIDCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string GetTargetingArrowText(Entity entity)
	{
		CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(entity.GetCardId());
		if (cardRecord == null || cardRecord.TargetArrowText == null)
		{
			return string.Empty;
		}
		int tag = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
		string arg = GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
		if (tag != 0)
		{
			CardDbfRecord record = GameDbf.Card.GetRecord(tag);
			if (record != null)
			{
				arg = record.Name;
			}
		}
		string text = string.Format(cardRecord.TargetArrowText, arg);
		return TextUtils.TransformCardText(entity, text);
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildText(entity);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildText(entity);
	}

	private static string BuildText(Entity entity)
	{
		string text = BuildFormattedText(entity.GetCardId(), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
		return TextUtils.TransformCardText(entity, text);
	}

	private static string BuildFormattedText(string cardID, int scriptDataNum1)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(cardID);
		string text = GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
		if (scriptDataNum1 != 0)
		{
			CardDbfRecord record = GameDbf.Card.GetRecord(scriptDataNum1);
			if (record != null)
			{
				text = record.Name;
			}
		}
		return TextUtils.TryFormat(rawCardTextInHand, text);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return TextUtils.TransformCardText(BuildFormattedText(entityDef.GetCardId(), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1)));
	}
}
