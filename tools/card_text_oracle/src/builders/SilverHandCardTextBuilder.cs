public class SilverHandCardTextBuilder : CardTextBuilder
{
	public SilverHandCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return FormatSilverHandText(base.BuildCardTextInHand(entity), GetRecruitStats(entity));
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return FormatSilverHandText(base.BuildCardTextInHand(entityDef), (atk: 1, hp: 1));
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		if (!(entity.GetCardTextHistoryData() is SilverHandCardTextHistoryData silverHandCardTextHistoryData))
		{
			Log.All.Print("SilverHandCardTextBuilder.BuildCardTextInHistory: entity {0} does not have a SilverHandCardTextBuilder object.", entity.GetEntityId());
			return string.Empty;
		}
		return FormatSilverHandText(base.BuildCardTextInHistory(entity), silverHandCardTextHistoryData.m_currentStats);
	}

	public override CardTextHistoryData CreateCardTextHistoryData()
	{
		return new SilverHandCardTextHistoryData();
	}

	private string FormatSilverHandText(string builtText, (int atk, int hp) recruitStats)
	{
		string text = "";
		if (recruitStats.atk == 8 || recruitStats.atk == 11 || recruitStats.atk == 18)
		{
			text = "n";
		}
		return TextUtils.TryFormat(builtText, recruitStats.atk + "/" + recruitStats.hp, text);
	}

	public static (int, int) GetRecruitStats(Entity entity)
	{
		Player controller = entity.GetController();
		if (controller != null)
		{
			return (controller.GetTag(GAME_TAG.SILVER_HAND_RECRUIT_ATK_BUFF) + 1, controller.GetTag(GAME_TAG.SILVER_HAND_RECRUIT_HP_BUFF) + 1);
		}
		Log.Gameplay.PrintError("Failed to find controller for entity: {0}", entity.ToString());
		return (1, 1);
	}
}
