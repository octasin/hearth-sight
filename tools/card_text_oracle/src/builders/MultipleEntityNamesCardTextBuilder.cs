public class MultipleEntityNamesCardTextBuilder : CardTextBuilder
{
	private static readonly GAME_TAG[] m_referencedTags = new GAME_TAG[10]
	{
		GAME_TAG.CARDTEXT_ENTITY_0,
		GAME_TAG.CARDTEXT_ENTITY_1,
		GAME_TAG.CARDTEXT_ENTITY_2,
		GAME_TAG.CARDTEXT_ENTITY_3,
		GAME_TAG.CARDTEXT_ENTITY_4,
		GAME_TAG.CARDTEXT_ENTITY_5,
		GAME_TAG.CARDTEXT_ENTITY_6,
		GAME_TAG.CARDTEXT_ENTITY_7,
		GAME_TAG.CARDTEXT_ENTITY_8,
		GAME_TAG.CARDTEXT_ENTITY_9
	};

	public MultipleEntityNamesCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildText(entity);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		if (entityDef == null)
		{
			return "";
		}
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
		string[] array = new string[m_referencedTags.Length];
		string text = GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
		for (int i = 0; i < m_referencedTags.Length; i++)
		{
			int tag = entityDef.GetTag(m_referencedTags[i]);
			if (tag == 0)
			{
				array[i] = text;
				continue;
			}
			Entity entity = GameState.Get().GetEntity(tag);
			if (entity == null || !entity.HasValidDisplayName())
			{
				array[i] = text;
			}
			else
			{
				array[i] = entity.GetName();
			}
		}
		object[] args = array;
		return TextUtils.TryFormat(rawCardTextInHand, args);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildText(entity);
	}

	private static string BuildText(Entity entity)
	{
		if (entity == null)
		{
			return "";
		}
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		string[] array = new string[m_referencedTags.Length];
		string text = GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
		for (int i = 0; i < m_referencedTags.Length; i++)
		{
			int tag = entity.GetTag(m_referencedTags[i]);
			if (tag == 0)
			{
				array[i] = "";
				continue;
			}
			Entity entity2 = GameState.Get().GetEntity(tag);
			if (entity2 == null)
			{
				array[i] = text;
			}
			else if (!entity2.HasValidDisplayName())
			{
				array[i] = text;
			}
			else if (entity2.IsControlledByOpposingSidePlayer() && !entity2.HasTag(GAME_TAG.REVEALED) && entity2.GetZone() != TAG_ZONE.PLAY)
			{
				array[i] = text;
			}
			else
			{
				array[i] = entity2.GetName();
			}
		}
		object[] args = array;
		string text2 = TextUtils.TryFormat(rawCardTextInHand, args);
		return TextUtils.TransformCardText(entity, text2);
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		GAME_TAG[] referencedTags = m_referencedTags;
		foreach (GAME_TAG gAME_TAG in referencedTags)
		{
			if (tagChange.tag == (int)gAME_TAG && card != null && card.GetActor() != null)
			{
				card.GetActor().UpdateTextComponents();
				break;
			}
		}
	}
}
