public class ReferenceScriptDataNum1Class : CardTextBuilder
{
	public ReferenceScriptDataNum1Class()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return TextUtils.TransformCardText(BuildFormattedText(entityDef.GetCardId(), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1)));
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildText(entity);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildText(entity);
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		if (tagChange.tag == 2)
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

	private static string BuildText(Entity entity)
	{
		string text = BuildFormattedText(entity.GetCardId(), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
		return TextUtils.TransformCardText(entity, text);
	}

	private static string GetAlternateCardText(string builtText, bool chooseAlternate)
	{
		int num = builtText.IndexOf('@');
		if (num < 0)
		{
			return builtText;
		}
		if (!chooseAlternate)
		{
			return builtText.Substring(0, num);
		}
		return builtText.Substring(num + 1);
	}

	private static string BuildFormattedText(string cardID, int classIndex)
	{
		string alternateCardText = GetAlternateCardText(CardTextBuilder.GetRawCardTextInHand(cardID), classIndex != 0);
		string text = string.Empty;
		if (classIndex != 0)
		{
			text = GameStrings.GetClassName((TAG_CLASS)classIndex);
		}
		return TextUtils.TryFormat(alternateCardText, text);
	}
}
