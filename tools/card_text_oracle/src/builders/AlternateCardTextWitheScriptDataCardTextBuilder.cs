using System.Reflection;
using Hearthstone;
using UnityEngine;

public class AlternateCardTextWitheScriptDataCardTextBuilder : CardTextBuilder
{
	public AlternateCardTextWitheScriptDataCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(Entity entity)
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
		string alternateTextSubstring = GetAlternateTextSubstring(rawCardTextInHand, entity);
		return SubstituteScriptDataNums(alternateTextSubstring, entity);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildCardTextInHand(entity);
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
		return TextUtils.TryFormat(rawText, "", GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_1), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_2), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_3), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_4), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_5), GetTagText(entity, GAME_TAG.TAG_SCRIPT_DATA_NUM_6));
	}

	private string GetTagText(EntityBase entityBase, GAME_TAG tag)
	{
		return entityBase.GetTag(tag).ToString();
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

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		switch ((GAME_TAG)tagChange.tag)
		{
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_1:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_2:
		case GAME_TAG.POWERED_UP:
		case GAME_TAG.USE_ALTERNATE_CARD_TEXT:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_3:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_4:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_5:
		case GAME_TAG.TAG_SCRIPT_DATA_NUM_6:
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdatePowersText();
			}
			break;
		default:
			base.OnTagChange(card, tagChange);
			break;
		}
	}
}
