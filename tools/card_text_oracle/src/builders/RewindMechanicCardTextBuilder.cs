public class RewindMechanicCardTextBuilder : CardTextBuilder
{
	public RewindMechanicCardTextBuilder()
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

	private string BuildText(Entity entity)
	{
		string text = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		if (entity.GetTag(GAME_TAG.USED_REWIND) > 0)
		{
			text = text.Replace("<b>Rewind</b>", "");
		}
		string text2 = TextUtils.TryFormat(text);
		return TextUtils.TransformCardText(entity, text2);
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		if (tagChange.tag == 3945 && card != null && card.GetActor() != null)
		{
			card.GetActor().UpdateTextComponents();
		}
	}
}
