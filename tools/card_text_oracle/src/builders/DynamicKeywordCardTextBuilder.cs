public class DynamicKeywordCardTextBuilder : CardTextBuilder
{
	public DynamicKeywordCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return TextUtils.TransformCardText(BuildFormatedText(entityDef.GetCardId(), entityDef.GetTag(GAME_TAG.DYNAMIC_KEYWORD1), entityDef.GetTag(GAME_TAG.DYNAMIC_KEYWORD2)));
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
		string text = BuildFormatedText(entity.GetCardId(), entity.GetTag(GAME_TAG.DYNAMIC_KEYWORD1), entity.GetTag(GAME_TAG.DYNAMIC_KEYWORD2));
		return TextUtils.TransformCardText(entity, text);
	}

	private static string BuildFormatedText(string cardID, int keyword1, int keyword2)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(cardID);
		string text = string.Empty;
		string text2 = string.Empty;
		if (keyword1 != 0)
		{
			text = GameStrings.GetKeywordName((GAME_TAG)keyword1);
		}
		if (keyword2 != 0)
		{
			text2 = GameStrings.GetKeywordName((GAME_TAG)keyword2);
		}
		return TextUtils.TryFormat(rawCardTextInHand, text, text2);
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		GAME_TAG tag = (GAME_TAG)tagChange.tag;
		if ((uint)(tag - 4161) <= 1u)
		{
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdateTextComponents();
			}
		}
		else
		{
			base.OnTagChange(card, tagChange);
		}
	}
}
