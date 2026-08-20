using System.Collections.Generic;

public class HeraldCardTextBuilder : CardTextBuilder
{
	public HeraldCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	private string GetHeraldColossalName(Entity entity)
	{
		return (TAG_CLASS)entity.GetController().GetTag(GAME_TAG.HERALD_COLOSSAL_CLASS) switch
		{
			TAG_CLASS.WARRIOR => GameStrings.Get("GAMEPLAY_HERALD_WARRIOR"), 
			TAG_CLASS.DEMONHUNTER => GameStrings.Get("GAMEPLAY_HERALD_DEMONHUNTER"), 
			TAG_CLASS.SHAMAN => GameStrings.Get("GAMEPLAY_HERALD_SHAMAN"), 
			TAG_CLASS.ROGUE => GameStrings.Get("GAMEPLAY_HERALD_ROGUE"), 
			TAG_CLASS.DEATHKNIGHT => GameStrings.Get("GAMEPLAY_HERALD_DEATHKNIGHT"), 
			TAG_CLASS.WARLOCK => GameStrings.Get("GAMEPLAY_HERALD_WARLOCK"), 
			_ => GameStrings.Get("GAMEPLAY_HERALD_DEFAULT"), 
		};
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		string text = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId()).Replace("{0}", GetHeraldColossalName(entity));
		text = text.Replace("{1}", entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString());
		return TextUtils.TransformCardText(entity, text);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		string text = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId()).Replace("{0}", GetHeraldColossalName(entity));
		text = text.Replace("{1}", entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString());
		return TextUtils.TransformCardText(entity, text);
	}

	private string GetHeraldColossalName(EntityDef entityDef)
	{
		DraftManager draftManager = DraftManager.Get();
		if (draftManager != null)
		{
			foreach (TAG_CLASS @class in draftManager.GetDraftDeck().GetClasses())
			{
				switch (@class)
				{
				case TAG_CLASS.WARRIOR:
					return GameStrings.Get("GAMEPLAY_HERALD_WARRIOR");
				case TAG_CLASS.DEMONHUNTER:
					return GameStrings.Get("GAMEPLAY_HERALD_DEMONHUNTER");
				case TAG_CLASS.SHAMAN:
					return GameStrings.Get("GAMEPLAY_HERALD_SHAMAN");
				case TAG_CLASS.ROGUE:
					return GameStrings.Get("GAMEPLAY_HERALD_ROGUE");
				case TAG_CLASS.DEATHKNIGHT:
					return GameStrings.Get("GAMEPLAY_HERALD_DEATHKNIGHT");
				case TAG_CLASS.WARLOCK:
					return GameStrings.Get("GAMEPLAY_HERALD_WARLOCK");
				}
			}
		}
		switch (entityDef.GetClass())
		{
		case TAG_CLASS.WARRIOR:
			return GameStrings.Get("GAMEPLAY_HERALD_WARRIOR");
		case TAG_CLASS.DEMONHUNTER:
			return GameStrings.Get("GAMEPLAY_HERALD_DEMONHUNTER");
		case TAG_CLASS.SHAMAN:
			return GameStrings.Get("GAMEPLAY_HERALD_SHAMAN");
		case TAG_CLASS.ROGUE:
			return GameStrings.Get("GAMEPLAY_HERALD_ROGUE");
		case TAG_CLASS.DEATHKNIGHT:
			return GameStrings.Get("GAMEPLAY_HERALD_DEATHKNIGHT");
		case TAG_CLASS.WARLOCK:
			return GameStrings.Get("GAMEPLAY_HERALD_WARLOCK");
		default:
		{
			List<TAG_CLASS> collectionManagerClasses = CollectionManager.GetCollectionManagerClasses();
			if (collectionManagerClasses.Count == 1)
			{
				switch (collectionManagerClasses[0])
				{
				case TAG_CLASS.WARRIOR:
					return GameStrings.Get("GAMEPLAY_HERALD_WARRIOR");
				case TAG_CLASS.DEMONHUNTER:
					return GameStrings.Get("GAMEPLAY_HERALD_DEMONHUNTER");
				case TAG_CLASS.SHAMAN:
					return GameStrings.Get("GAMEPLAY_HERALD_SHAMAN");
				case TAG_CLASS.ROGUE:
					return GameStrings.Get("GAMEPLAY_HERALD_ROGUE");
				case TAG_CLASS.DEATHKNIGHT:
					return GameStrings.Get("GAMEPLAY_HERALD_DEATHKNIGHT");
				case TAG_CLASS.WARLOCK:
					return GameStrings.Get("GAMEPLAY_HERALD_WARLOCK");
				}
			}
			return GameStrings.Get("GAMEPLAY_HERALD_DEFAULT");
		}
		}
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return TextUtils.TransformCardText(CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId()).Replace("{0}", GetHeraldColossalName(entityDef)).Replace("{1}", entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString()));
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		if (tagChange.tag == 4534 || tagChange.tag == 2)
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
