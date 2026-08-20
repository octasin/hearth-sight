public class ReferenceScriptDataNum1EntityCardTextBuilder : CardTextBuilder
{
	public ReferenceScriptDataNum1EntityCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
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
		string text = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		if (text.Contains('@'))
		{
			string newValue = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
			text = text.Replace("@", newValue);
		}
		Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
		string text2 = ((entity2 != null && entity2.HasValidDisplayName()) ? entity2.GetName() : GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY"));
		text = TextUtils.TryFormat(text, text2);
		return TextUtils.TransformCardText(entity, text);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
		string format;
		if (rawCardTextInHand.Contains('@'))
		{
			string newValue = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
			format = rawCardTextInHand.Replace("@", newValue);
		}
		else
		{
			format = rawCardTextInHand;
		}
		return TextUtils.TryFormat(format, GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY"));
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		GAME_TAG tag = (GAME_TAG)tagChange.tag;
		if ((uint)(tag - 2) <= 1u)
		{
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdateTextComponents();
				InputManager.Get().ForceRefreshTargetingArrowText();
			}
		}
		else
		{
			base.OnTagChange(card, tagChange);
		}
	}

	public override string GetTargetingArrowText(Entity entity)
	{
		Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
		string text = ((entity2 != null && entity2.HasValidDisplayName()) ? entity2.GetName() : GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY"));
		CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(entity.GetCardId());
		string text2 = string.Empty;
		if (cardRecord != null && cardRecord.TargetArrowText != null)
		{
			text2 = cardRecord.TargetArrowText.GetString();
		}
		string newValue = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
		return TextUtils.TransformCardText(TextUtils.TryFormat(text2.Replace("@", newValue), text));
	}
}
