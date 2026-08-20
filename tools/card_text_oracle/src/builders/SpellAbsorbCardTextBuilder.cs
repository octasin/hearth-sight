public class SpellAbsorbCardTextBuilder : CardTextBuilder
{
	public SpellAbsorbCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		string builtText = base.BuildCardTextInHand(entity);
		string alternateCardText = GetAlternateCardText(builtText, entity);
		return GetReferrencedSpellText(alternateCardText, entity);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		string builtText = base.BuildCardTextInHand(entityDef);
		return GetAlternateCardText(builtText);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		string builtText = base.BuildCardTextInHand(entity);
		string alternateCardText = GetAlternateCardText(builtText, entity);
		return GetReferrencedSpellText(alternateCardText, entity);
	}

	private string GetAlternateCardText(string builtText, Entity entity)
	{
		int num = builtText.IndexOf('@');
		if (num < 0)
		{
			return builtText;
		}
		int tag = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
		for (int i = 0; i < tag; i++)
		{
			builtText = builtText.Substring(num + 1);
			num = builtText.IndexOf('@');
			if (num < 0)
			{
				break;
			}
		}
		if (num >= 0)
		{
			builtText = builtText.Substring(0, num);
		}
		return builtText;
	}

	private string GetAlternateCardText(string builtText)
	{
		int num = builtText.IndexOf('@');
		if (num < 0)
		{
			return builtText;
		}
		return builtText.Substring(0, num);
	}

	private string GetReferrencedSpellText(string alternateText, Entity entity)
	{
		Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1));
		if (entity2 == null || !entity2.HasValidDisplayName())
		{
			return alternateText;
		}
		string text = string.Format(alternateText, entity2.GetName());
		return TextUtils.TransformCardText(entity, text);
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		if (tagChange.tag == 2)
		{
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdatePowersText();
			}
		}
		else
		{
			base.OnTagChange(card, tagChange);
		}
	}
}
