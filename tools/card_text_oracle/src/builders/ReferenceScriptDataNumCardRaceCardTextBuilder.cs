public class ReferenceScriptDataNumCardRaceCardTextBuilder : CardTextBuilder
{
	public ReferenceScriptDataNumCardRaceCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	private static string GetRaceString(TAG_RACE race, int count)
	{
		if (count > 1)
		{
			return GameStrings.GetRaceNameBattlegrounds(race);
		}
		return GameStrings.GetRaceName(race);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return TextUtils.TransformCardText(BuildFormatedText(entityDef.GetCardId(), entityDef.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_4), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_5), entityDef.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6)));
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildText(entity);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildText(entity);
	}

	private static string BuildText(Entity entity)
	{
		string text = BuildFormatedText(entity.GetCardId(), entity.GetTag(GAME_TAG.QUEST_PROGRESS_TOTAL), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_4), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_5), entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_6));
		return TextUtils.TransformCardText(entity, text);
	}

	private static string BuildFormatedText(string cardID, int count, int scriptDataNum1, int scriptDataNum2, int scriptDataNum3, int scriptDataNum4, int scriptDataNum5, int scriptDataNum6)
	{
		string text = CardTextBuilder.GetRawCardTextInHand(cardID);
		if (count != 0)
		{
			text = text.Replace("@", count.ToString());
		}
		string[] array = new string[6];
		int[] array2 = new int[6] { scriptDataNum1, scriptDataNum2, scriptDataNum3, scriptDataNum4, scriptDataNum5, scriptDataNum6 };
		for (int i = 0; i < 6; i++)
		{
			array[i] = ((array2[i] != 0) ? GetRaceString((TAG_RACE)array2[i], count) : string.Empty);
		}
		return TextUtils.TryFormat(text, array[0], array[1], array[2], array[3], array[4], array[5]);
	}
}
