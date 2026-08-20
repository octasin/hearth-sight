public class DrustvarHorrorTargetingTextBuilder : ReferenceScriptDataNum1Num2EntityCardTextBuilder
{
	public override string GetTargetingArrowText(Entity entity)
	{
		CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(entity.GetCardId());
		if (cardRecord == null || cardRecord.TargetArrowText == null)
		{
			return string.Empty;
		}
		Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_1));
		if (entity2 == null || !entity2.HasValidDisplayName())
		{
			return string.Empty;
		}
		string text = string.Format(cardRecord.TargetArrowText, entity2.GetName());
		return TextUtils.TransformCardText(entity, text);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return TextUtils.TransformCardText(string.Format(CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId()), GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY"), GameStrings.Get("GAMEPLAY_UNKNOWN_CREATED_BY")));
	}
}
