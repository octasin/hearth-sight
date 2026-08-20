public class ReferenceScriptDataNum1EntityPower : CardTextBuilder
{
	private static bool m_building;

	public ReferenceScriptDataNum1EntityPower()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		string text = base.BuildCardTextInHand(entityDef);
		int num = text.IndexOf('@');
		if (num >= 0)
		{
			text = text.Substring(0, num);
		}
		return text;
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildTextWithReferenceEntityPower(entity);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildTextWithReferenceEntityPower(entity);
	}

	private string GetAlternateCardText(string builtText, int alternateCardTextIndex)
	{
		int num = builtText.IndexOf('@');
		if (num < 0)
		{
			return builtText;
		}
		for (int i = 0; i < alternateCardTextIndex; i++)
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

	private string BuildTextWithReferenceEntityPower(Entity entity)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		string alternateCardText;
		if (m_building)
		{
			alternateCardText = GetAlternateCardText(rawCardTextInHand, 0);
			return TextUtils.TransformCardText(entity, alternateCardText);
		}
		Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
		m_building = true;
		if (entity2 != null)
		{
			rawCardTextInHand = GetAlternateCardText(rawCardTextInHand, 1);
			string text = entity2.GetCardTextBuilder().BuildCardTextInHand(entity2);
			text = text.Replace('\n', ' ');
			text = text.Replace("[x]", "");
			alternateCardText = TextUtils.TryFormat(rawCardTextInHand, text);
		}
		else
		{
			alternateCardText = GetAlternateCardText(rawCardTextInHand, 0);
		}
		m_building = false;
		return TextUtils.TransformCardText(entity, alternateCardText);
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
}
