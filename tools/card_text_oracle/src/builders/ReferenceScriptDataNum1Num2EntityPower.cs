public class ReferenceScriptDataNum1Num2EntityPower : CardTextBuilder
{
	private static bool m_building;

	public ReferenceScriptDataNum1Num2EntityPower()
	{
		m_useEntityForTextInPlay = true;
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

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildTextWithReferenceEntityPowers(entity);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildTextWithReferenceEntityPowers(entity);
	}

	private string BuildTextWithReferenceEntityPowers(Entity entity)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		string alternateCardText;
		if (m_building)
		{
			alternateCardText = GetAlternateCardText(rawCardTextInHand, 0);
			return TextUtils.TransformCardText(entity, alternateCardText);
		}
		Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1));
		Entity entity3 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2));
		m_building = true;
		if (entity2 != null && entity3 != null)
		{
			rawCardTextInHand = GetAlternateCardText(rawCardTextInHand, 1);
			string text = entity2.GetCardTextBuilder().BuildCardTextInHand(entity2);
			string text2 = entity3.GetCardTextBuilder().BuildCardTextInHand(entity3);
			text = text.Replace('\n', ' ');
			text = text.Replace("[x]", "");
			text2 = text2.Replace('\n', ' ');
			text2 = text2.Replace("[x]", "");
			alternateCardText = string.Format(rawCardTextInHand, text, text2);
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
		switch ((GAME_TAG)tagChange.tag)
		{
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_1:
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdateTextComponents();
			}
			break;
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_2:
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdateTextComponents();
			}
			break;
		default:
			base.OnTagChange(card, tagChange);
			break;
		}
	}
}
