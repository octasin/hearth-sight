public class BattlegroundsDeepBluesCardTextBuilder : CardTextBuilder
{
	public BattlegroundsDeepBluesCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		string text = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString();
		string text2 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
		string text3 = TextUtils.TryFormat(rawCardTextInHand, text, text2);
		return TextUtils.TransformCardText(entity, text3);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		string text = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString();
		string text2 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
		string text3 = TextUtils.TryFormat(rawCardTextInHand, text, text2);
		return TextUtils.TransformCardText(entity, text3);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
		Entity entity = m_controller;
		if (ZoneMgr.Get() != null && ZoneMgr.Get().IsBattlegroundShoppingPhase())
		{
			entity = GameState.Get().GetLocalSidePlayer();
		}
		int num = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
		int num2 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
		if (entity != null)
		{
			num *= 1 + entity.GetTag(GAME_TAG.BACON_DEEP_BLUE);
			num2 *= 1 + entity.GetTag(GAME_TAG.BACON_DEEP_BLUE);
		}
		return TextUtils.TransformCardText(TextUtils.TryFormat(rawCardTextInHand, num, num2));
	}

	public override string GetTargetingArrowText(Entity entity)
	{
		string targetingArrowText = base.GetTargetingArrowText(entity);
		string text = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString();
		string text2 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
		return TextUtils.TransformCardText(TextUtils.TryFormat(targetingArrowText, text, text2));
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		GAME_TAG tag = (GAME_TAG)tagChange.tag;
		if ((uint)(tag - 2) <= 1u)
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
