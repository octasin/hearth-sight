using System.Collections.Generic;
using System.Reflection;
using Hearthstone;
using UnityEngine;

public class MultiAltTextScriptDataNumsCardTextBuilder : CardTextBuilder
{
	public enum TagReferenceType
	{
		None,
		CardDBID
	}

	private Dictionary<GAME_TAG, TagReferenceType> m_GameTagToTagReferenceType;

	public MultiAltTextScriptDataNumsCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public void SetTagRefType(GAME_TAG tag, TagReferenceType tagRefType)
	{
		if (m_GameTagToTagReferenceType == null)
		{
			m_GameTagToTagReferenceType = new Dictionary<GAME_TAG, TagReferenceType>();
		}
		m_GameTagToTagReferenceType.TryAdd(tag, tagRefType);
	}

	private int GetAltTextIndexFromGameState(EntityDef entityDef)
	{
		if (GameState.Get() == null)
		{
			return 0;
		}
		if (GameState.Get().GetGameEntity() == null)
		{
			return 0;
		}
		if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_ALT_TAVERN_SYSTEM_ACTIVE))
		{
			return entityDef.GetTag(GAME_TAG.HAS_TIMEWARPED_TAVERN_ALT_TEXT);
		}
		return 0;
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
			string format = MethodBase.GetCurrentMethod().ReflectedType.Name + "." + MethodBase.GetCurrentMethod().Name + "(): " + $"index of alternate text ({num}) on Entity {entity.GetEntityId()} ({entity.GetName()}) " + $"is outside of the valid range [0, {array.Length - 1}]. Value rounded to nearest valid one.";
			Log.Gameplay.PrintWarning(format);
			num = Mathf.Clamp(num, 0, array.Length - 1);
		}
		return array[num];
	}

	private string GetAlternateTextSubstring(string baseText, EntityDef entityDef)
	{
		if (string.IsNullOrEmpty(baseText) || entityDef == null)
		{
			return string.Empty;
		}
		string[] array = baseText.Split('@');
		int num = entityDef.GetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT);
		if (num == 0)
		{
			num = GetAltTextIndexFromGameState(entityDef);
		}
		if (num < 0 || num >= array.Length)
		{
			string format = MethodBase.GetCurrentMethod().ReflectedType.Name + "." + MethodBase.GetCurrentMethod().Name + "(): " + $"index of alternate text ({num}) on EntityDef ({entityDef.GetName()}) " + $"is outside of the valid range [0, {array.Length - 1}]. Value rounded to nearest valid one.";
			Log.Gameplay.PrintWarning(format);
			num = Mathf.Clamp(num, 0, array.Length - 1);
		}
		return array[num];
	}

	private string SubstituteScriptDataNums(string rawText, Entity entity)
	{
		if (string.IsNullOrEmpty(rawText))
		{
			return string.Empty;
		}
		if (entity == null)
		{
			return rawText;
		}
		return TextUtils.TryFormat(rawText, GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_1), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_2), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_3), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_4), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_5), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_6));
	}

	private string SubstituteScriptDataNums(string rawText, EntityDef entityDef)
	{
		if (string.IsNullOrEmpty(rawText))
		{
			return string.Empty;
		}
		if (entityDef == null)
		{
			return rawText;
		}
		return TextUtils.TryFormat(rawText, GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_1), GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_2), GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_3), GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_4), GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_5), GetTagText(entityDef, GAME_TAG.TAG_SCRIPT_DATA_NUM_6));
	}

	private string GetTagText(EntityBase entityBase, GAME_TAG tag)
	{
		if (m_GameTagToTagReferenceType == null || !m_GameTagToTagReferenceType.TryGetValue(tag, out var value))
		{
			value = TagReferenceType.None;
		}
		if (value == TagReferenceType.CardDBID)
		{
			return GetTagText_CardDBID(entityBase, tag);
		}
		return entityBase.GetTag(tag).ToString();
	}

	private string GetTagText_CardDBID(EntityBase entityBase, GAME_TAG tag)
	{
		int tag2 = entityBase.GetTag(tag);
		string result = GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY");
		if (tag2 != 0)
		{
			CardDbfRecord record = GameDbf.Card.GetRecord(tag2);
			if (record != null)
			{
				result = record.Name;
			}
		}
		return result;
	}

	private string BuildCardTextForEntity(Entity entity)
	{
		if (entity == null)
		{
			if (HearthstoneApplication.IsPublic())
			{
				return "Error: parameter entity in " + MethodBase.GetCurrentMethod().ReflectedType.Name + "." + MethodBase.GetCurrentMethod().Name + "() is null.";
			}
			return string.Empty;
		}
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		string text = SubstituteScriptDataNums(rawCardTextInHand, entity);
		string baseText = TextUtils.TransformCardText(entity, text);
		return GetAlternateTextSubstring(baseText, entity);
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildCardTextForEntity(entity);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
		string baseText = TextUtils.TransformCardText(SubstituteScriptDataNums(rawCardTextInHand, entityDef));
		return GetAlternateTextSubstring(baseText, entityDef);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildCardTextForEntity(entity);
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
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_5:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_6:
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
