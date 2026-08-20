using UnityEngine;

public class BattlegroundsTavernSpellCardTextBuilder : CardTextBuilder
{
	public BattlegroundsTavernSpellCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	private string GetAlternateTextSubstring(string baseText, Entity entity)
	{
		if (string.IsNullOrEmpty(baseText) || entity == null)
		{
			return string.Empty;
		}
		string[] array = baseText.Split('@');
		int num = GetAltTextIndex(entity);
		if (num < 0 || num >= array.Length)
		{
			num = Mathf.Clamp(num, 0, array.Length - 1);
		}
		return array[num];
	}

	private string GetAlternateTextSubstring(string baseText, int desiredAltTextIndex)
	{
		if (string.IsNullOrEmpty(baseText))
		{
			return string.Empty;
		}
		string[] array = baseText.Split('@');
		if (desiredAltTextIndex < 0 || desiredAltTextIndex >= array.Length)
		{
			desiredAltTextIndex = Mathf.Clamp(desiredAltTextIndex, 0, array.Length - 1);
		}
		return array[desiredAltTextIndex];
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		rawCardTextInHand = GetAlternateTextSubstring(rawCardTextInHand, entity);
		string text = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1).ToString();
		string text2 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2).ToString();
		string text3 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3).ToString();
		string text4 = entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_4).ToString();
		string text5 = TextUtils.TryFormat(rawCardTextInHand, text, text2, text3, text4);
		return TextUtils.TransformCardText(entity, text5);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildCardTextInHand(entity.GetEntityDef());
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
		int desiredAltTextIndex = 0;
		Entity entity = m_controller;
		if (ZoneMgr.Get() != null && ZoneMgr.Get().IsBattlegroundShoppingPhase())
		{
			entity = GameState.Get().GetLocalSidePlayer();
		}
		if (entity != null)
		{
			if (entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE) > 0 && entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1) == 0)
			{
				desiredAltTextIndex = 1;
			}
			else if (entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE) > 0 && entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2) == 0)
			{
				desiredAltTextIndex = 1;
			}
		}
		rawCardTextInHand = GetAlternateTextSubstring(rawCardTextInHand, desiredAltTextIndex);
		int num = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1);
		int num2 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2);
		int num3 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3);
		int num4 = entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_4);
		if (entity != null)
		{
			num += entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
			num2 += entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
			num3 += entity.GetTag(GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE);
			num4 += entity.GetTag(GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE);
		}
		if (m_source != null)
		{
			num += m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK);
			num2 += m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH);
			num3 += m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_ATK);
			num4 += m_source.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_TEXT_ADDITIONAL_HEALTH);
		}
		return TextUtils.TransformCardText(TextUtils.TryFormat(rawCardTextInHand, num, num2, num3, num4));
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
		switch ((GAME_TAG)tagChange.tag)
		{
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_1:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_2:
		case GAME_TAG.USE_ALTERNATE_CARD_TEXT:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_3:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_4:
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
