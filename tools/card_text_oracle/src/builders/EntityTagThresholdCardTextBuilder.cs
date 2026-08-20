public class EntityTagThresholdCardTextBuilder : CardTextBuilder
{
	public override string BuildCardTextInHand(Entity entity)
	{
		GAME_TAG tag = (GAME_TAG)entity.GetTag(GAME_TAG.ENTITY_TAG_THRESHOLD_TAG_ID);
		int tag2 = entity.GetTag(tag);
		int tag3 = entity.GetTag(GAME_TAG.ENTITY_TAG_THRESHOLD_VALUE);
		string text = base.BuildCardTextInHand(entity);
		int num = text.IndexOf('@');
		int num2 = text.IndexOf('@', num + 1);
		if (num >= 0 && num2 >= 0)
		{
			string text2 = text.Substring(0, num);
			if (tag2 >= tag3)
			{
				text2 += text.Substring(num2 + 1);
			}
			else
			{
				int length = num2 - num - 1;
				text2 += text.Substring(num + 1, length);
				text2 = TextUtils.TryFormat(text2, tag3 - tag2);
			}
			text = text2;
		}
		return text;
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

	public override string BuildCardTextInHistory(Entity entity)
	{
		string text = base.BuildCardTextInHistory(entity);
		int num = text.IndexOf('@');
		if (num >= 0)
		{
			text = text.Substring(0, num);
		}
		return text;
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
