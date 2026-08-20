using Assets;

public class CardTextBuilder
{
	protected Entity m_controller;

	protected Entity m_source;

	protected bool m_useEntityForTextInPlay;

	protected bool m_useEntityForTextInHand;

	private static CardTextBuilder m_fallbackCardTextBuilder;

	public CardTextBuilder()
	{
		m_useEntityForTextInPlay = false;
	}

	public static string GetRawCardTextInHand(string cardId)
	{
		CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(cardId);
		if (cardRecord != null && cardRecord.TextInHand != null)
		{
			return cardRecord.TextInHand;
		}
		return string.Empty;
	}

	protected int GetAltTextIndex(Entity entity)
	{
		int tag = entity.GetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT);
		if (tag == 0)
		{
			return 0;
		}
		if (entity.HasTag(GAME_TAG.SUPPRESS_ALT_CARD_TEXT_FOR_OPPONENT))
		{
			if (GameState.Get() != null && (GameState.Get().IsMulliganPhase() || GameState.Get().IsMulliganPhasePending()))
			{
				return 0;
			}
			if (entity.GetController() != GameState.Get().GetFriendlySidePlayer())
			{
				return 0;
			}
		}
		return tag;
	}

	public static string GetRawCardName(EntityDef entityDef)
	{
		CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(entityDef.GetCardId());
		if (cardRecord != null && cardRecord.Name != null)
		{
			return cardRecord.Name.GetString() ?? entityDef.GetDebugName();
		}
		return entityDef.GetDebugName();
	}

	public static string GetDefaultCardTextInHand(EntityDef entityDef)
	{
		return TextUtils.TransformCardText(GetRawCardTextInHand(entityDef.GetCardId()));
	}

	public static CardTextBuilder GetFallbackCardTextBuilder()
	{
		if (m_fallbackCardTextBuilder == null)
		{
			m_fallbackCardTextBuilder = CardTextBuilderFactory.Create(Assets.Card.CardTextBuilderType.DEFAULT);
		}
		return m_fallbackCardTextBuilder;
	}

	public static string GetDefaultCardName(EntityDef entityDef)
	{
		if (GameState.Get() != null && GameState.Get().IsMulliganPhase() && CollectionManager.Get().IsBattlegroundsHeroCard(entityDef.GetCardId()))
		{
			int skinCardId = GameUtils.TranslateCardIdToDbId(entityDef.GetCardId());
			if (CollectionManager.Get().GetBattlegroundsHeroSkinIdForSkinCardId(skinCardId, out var skinId) && CollectionManager.Get().GetBattlegroundsBaseCardIdForHeroSkinId(skinId, out var baseHeroCardId))
			{
				CardDbfRecord record = GameDbf.Card.GetRecord(baseHeroCardId);
				if (record != null && record.Name != null && !string.IsNullOrEmpty(record.Name.GetString()))
				{
					return TextUtils.TransformCardText(record.Name.GetString());
				}
			}
		}
		return TextUtils.TransformCardText(GetRawCardName(entityDef));
	}

	public virtual string BuildCardName(Entity entity)
	{
		return TextUtils.TryFormat(GetDefaultCardName(entity.GetEntityDef()), entity.GetTag(GAME_TAG.CARD_NAME_DATA_1));
	}

	public virtual string BuildCardName(EntityDef entityDef)
	{
		return TextUtils.TryFormat(GetDefaultCardName(entityDef), entityDef.GetTag(GAME_TAG.CARD_NAME_DATA_1));
	}

	public virtual string BuildCardTextInHand(Entity entity)
	{
		return TextUtils.TransformCardText(entity, GetRawCardTextInHand(entity.GetCardId()));
	}

	public virtual string BuildCardTextInHand(EntityDef entityDef)
	{
		return GetDefaultCardTextInHand(entityDef);
	}

	public virtual bool ContainsBonusDamageToken(Entity entity)
	{
		return TextUtils.HasBonusDamage(GetRawCardTextInHand(entity.GetCardId()));
	}

	public virtual bool ContainsBonusHealingToken(Entity entity)
	{
		return TextUtils.HasBonusHealing(GetRawCardTextInHand(entity.GetCardId()));
	}

	public virtual string BuildCardTextInHistory(Entity entity)
	{
		CardTextHistoryData cardTextHistoryData = entity.GetCardTextHistoryData();
		if (cardTextHistoryData == null)
		{
			Log.All.Print("CardTextBuilder.BuildCardTextInHistory: entity {0} does not have a CardTextHistoryData object.", entity.GetEntityId());
			return "";
		}
		EntityDef entityDef = entity.GetEntityDef();
		string rawCardTextInHand = GetRawCardTextInHand(entity.GetCardId() ?? entityDef.GetCardId());
		return TextUtils.TransformCardText(entity, cardTextHistoryData, rawCardTextInHand);
	}

	public virtual CardTextHistoryData CreateCardTextHistoryData()
	{
		return new CardTextHistoryData();
	}

	public virtual string GetTargetingArrowText(Entity entity)
	{
		CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(entity.GetCardId());
		if (cardRecord == null || cardRecord.TargetArrowText == null)
		{
			return string.Empty;
		}
		return TextUtils.TransformCardText(entity, cardRecord.TargetArrowText.GetString());
	}

	public virtual void OnTagChange(Card card, TagDelta tagChange)
	{
		switch ((GAME_TAG)tagChange.tag)
		{
		case GAME_TAG.OVERRIDECARDTEXTBUILDER:
			if (card != null && card.GetActor() != null)
			{
				Actor actor = card.GetActor();
				if (actor.GetEntity() != null && actor.GetEntity().GetEntityDef() != null)
				{
					actor.GetEntity().GetEntityDef().ClearCardTextBuilder();
				}
				actor.UpdatePowersText();
			}
			break;
		case GAME_TAG.CURRENT_SPELLPOWER_BASE:
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdatePowersText();
			}
			break;
		}
	}

	public void SetController(Entity controller)
	{
		m_controller = controller;
	}

	public void SetSource(Entity source)
	{
		m_source = source;
	}

	public bool ShouldUseEntityForTextInPlay()
	{
		return m_useEntityForTextInPlay;
	}

	public bool ShouldUseEntityForTextInHand()
	{
		return m_useEntityForTextInPlay;
	}
}
